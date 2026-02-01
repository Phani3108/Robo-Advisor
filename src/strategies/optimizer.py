"""
Strategy optimization module.

This module provides functionality for optimizing trading strategy parameters
using various optimization techniques like grid search, genetic algorithms, etc.
"""

from typing import Dict, Any, List, Tuple, Optional, Callable
import numpy as np
import pandas as pd
from tqdm import tqdm
from ..utils.logging import get_logger

logger = get_logger(__name__)

class StrategyOptimizer:
    """
    Optimizes strategy parameters using various optimization techniques.
    """
    
    def __init__(self, strategy_class: type, default_params: Dict[str, Any]):
        """
        Initialize the StrategyOptimizer.
        
        Args:
            strategy_class: The strategy class to optimize
            default_params: Default parameters for the strategy
        """
        self.strategy_class = strategy_class
        self.default_params = default_params
    
    def grid_search(
        self,
        data: pd.DataFrame,
        param_grid: Dict[str, List[Any]],
        metric: Callable[[pd.Series, pd.Series], float],
        initial_capital: float = 10000.0,
        progress: bool = True
    ) -> Dict[str, Any]:
        """
        Perform grid search over parameter combinations.
        
        Args:
            data: Input data for backtesting
            param_grid: Dictionary of parameters and their possible values
            metric: Function to calculate performance metric (higher is better)
            initial_capital: Initial capital for backtesting
            progress: Whether to show progress bar
            
        Returns:
            Dictionary with best parameters and their score
        """
        from itertools import product
        
        # Generate all parameter combinations
        param_names = list(param_grid.keys())
        param_values = list(product(*[param_grid[p] for p in param_names]))
        
        best_score = -np.inf
        best_params = None
        
        # Evaluate each parameter combination
        iterator = tqdm(param_values, disable=not progress, desc="Grid Search")
        for values in iterator:
            params = dict(zip(param_names, values))
            
            try:
                # Create and run strategy
                strategy = self.strategy_class(params)
                signals = strategy.calculate_signals(data)
                
                # Calculate performance metric
                # Note: In a real implementation, you'd run a full backtest here
                returns = data['close'].pct_change() * signals.shift(1)
                score = metric(returns, data['close'])
                
                # Update best parameters if current score is better
                if score > best_score:
                    best_score = score
                    best_params = params
                    
                    if progress:
                        iterator.set_postfix(best_score=best_score, **best_params)
                        
            except Exception as e:
                logger.warning(f"Error with params {params}: {str(e)}")
                continue
        
        return {
            'best_params': best_params,
            'best_score': best_score
        }
    
    def optimize(
        self,
        data: pd.DataFrame,
        optimization_method: str = 'grid_search',
        param_grid: Optional[Dict[str, List[Any]]] = None,
        metric: Optional[Callable[[pd.Series, pd.Series], float]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Optimize strategy parameters using the specified method.
        
        Args:
            data: Input data for optimization
            optimization_method: Optimization method to use ('grid_search', 'bayesian', 'genetic')
            param_grid: Parameter grid for optimization (required for grid_search)
            metric: Performance metric function (higher is better)
            **kwargs: Additional arguments for the optimization method
            
        Returns:
            Dictionary with optimization results
        """
        if metric is None:
            # Default metric: Sharpe ratio
            def sharpe_ratio(returns, prices):
                excess_returns = returns - 0.02/252  # Risk-free rate
                return np.sqrt(252) * excess_returns.mean() / (returns.std() + 1e-10)
            metric = sharpe_ratio
        
        if optimization_method == 'grid_search':
            if param_grid is None:
                raise ValueError("param_grid must be provided for grid_search")
            return self.grid_search(data, param_grid, metric, **kwargs)
        
        elif optimization_method == 'bayesian':
            return self._bayesian_optimization(data, metric, **kwargs)
            
        elif optimization_method == 'genetic':
            return self._genetic_optimization(data, metric, **kwargs)
            
        else:
            raise ValueError(f"Unsupported optimization method: {optimization_method}")
    
    def _bayesian_optimization(
        self,
        data: pd.DataFrame,
        metric: Callable[[pd.Series, pd.Series], float],
        n_iter: int = 100,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Perform Bayesian optimization of strategy parameters.
        
        Args:
            data: Input data for optimization
            metric: Performance metric function
            n_iter: Number of iterations
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with best parameters and score
        """
        try:
            from skopt import gp_minimize
            from skopt.space import Real, Integer, Categorical
            from skopt.utils import use_named_args
            
            # Define parameter space
            space = [
                Integer(5, 50, name='window'),
                Real(0.01, 0.2, name='threshold')
            ]
            
            @use_named_args(space)
            def objective(**params):
                try:
                    strategy = self.strategy_class(params)
                    signals = strategy.calculate_signals(data)
                    returns = data['close'].pct_change() * signals.shift(1)
                    return -metric(returns, data['close'])  # Negative for minimization
                except Exception as e:
                    logger.warning(f"Error in Bayesian optimization: {str(e)}")
                    return 0.0  # Return worst possible score
            
            # Run optimization
            result = gp_minimize(
                objective,
                space,
                n_calls=n_iter,
                random_state=42,
                **kwargs
            )
            
            # Get best parameters
            best_params = dict(zip([dim.name for dim in space], result.x))
            best_score = -result.fun  # Convert back to maximization
            
            return {
                'best_params': best_params,
                'best_score': best_score,
                'optimizer_result': result
            }
            
        except ImportError:
            logger.error("scikit-optimize not installed. Please install it with: pip install scikit-optimize")
            return {'error': 'scikit-optimize not installed'}
    
    def _genetic_optimization(
        self,
        data: pd.DataFrame,
        metric: Callable[[pd.Series, pd.Series], float],
        population_size: int = 50,
        n_generations: int = 10,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Perform genetic algorithm optimization of strategy parameters.
        
        Args:
            data: Input data for optimization
            metric: Performance metric function
            population_size: Size of the population
            n_generations: Number of generations
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with best parameters and score
        """
        try:
            from deap import base, creator, tools, algorithms
            import random
            
            # Define parameter types and ranges
            param_ranges = {
                'window': (5, 50, int),
                'threshold': (0.01, 0.2, float)
            }
            
            # Create fitness and individual classes
            creator.create("FitnessMax", base.Fitness, weights=(1.0,))
            creator.create("Individual", list, fitness=creator.FitnessMax)
            
            # Initialize toolbox
            toolbox = base.Toolbox()
            
            # Define parameter sampling
            for i, (name, (low, high, dtype)) in enumerate(param_ranges.items()):
                if dtype == int:
                    toolbox.register(f"attr_{i}", random.randint, low, high)
                else:  # float
                    toolbox.register(f"attr_{i}", random.uniform, low, high)
            
            # Create individual and population
            toolbox.register(
                "individual",
                tools.initCycle,
                creator.Individual,
                (getattr(toolbox, f"attr_{i}") for i in range(len(param_ranges))),
                n=1
            )
            toolbox.register("population", tools.initRepeat, list, toolbox.individual)
            
            # Evaluation function
            def evaluate(individual):
                try:
                    params = {
                        name: dtype(individual[i])
                        for i, ((name, (_, _, dtype))) in enumerate(param_ranges.items())
                    }
                    strategy = self.strategy_class(params)
                    signals = strategy.calculate_signals(data)
                    returns = data['close'].pct_change() * signals.shift(1)
                    return (metric(returns, data['close']),)
                except Exception as e:
                    logger.warning(f"Error in genetic evaluation: {str(e)}")
                    return (0.0,)  # Worst possible score
            
            # Register genetic operators
            toolbox.register("evaluate", evaluate)
            toolbox.register("mate", tools.cxTwoPoint)
            toolbox.register("mutate", tools.mutGaussian, mu=0, sigma=1, indpb=0.2)
            toolbox.register("select", tools.selTournament, tournsize=3)
            
            # Create initial population
            pop = toolbox.population(n=population_size)
            
            # Run genetic algorithm
            algorithms.eaSimple(
                pop, toolbox,
                cxpb=0.5,  # Crossover probability
                mutpb=0.2,  # Mutation probability
                ngen=n_generations,
                verbose=False
            )
            
            # Get best individual
            best_individual = tools.selBest(pop, k=1)[0]
            best_score = best_individual.fitness.values[0]
            
            # Convert to parameter dictionary
            best_params = {
                name: dtype(best_individual[i])
                for i, ((name, (_, _, dtype))) in enumerate(param_ranges.items())
            }
            
            return {
                'best_params': best_params,
                'best_score': best_score,
                'population': pop
            }
            
        except ImportError:
            logger.error("DEAP not installed. Please install it with: pip install deap")
            return {'error': 'DEAP not installed'}
