import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Button,
  Paper,
  Grid,
  Card,
  CardContent,
  CardActions,
  Divider,
  CircularProgress,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  MenuItem,
  IconButton,
  Tooltip,
  useTheme,
} from '@mui/material';
import {
  Add as AddIcon,
  Edit as EditIcon,
  Delete as DeleteIcon,
  ShowChart as ChartIcon,
  AccountBalance as PortfolioIcon,
  AttachMoney as MoneyIcon,
  TrendingUp as TrendIcon,
  TrendingDown as DownTrendIcon,
} from '@mui/icons-material';
import { DataGrid } from '@mui/x-data-grid';
import { usePortfolio } from '../hooks/usePortfolio';
import { useMarketData } from '../hooks/useMarketData';
import { formatCurrency, formatPercentage } from '../utils/formatters';

// Portfolio form component
const PortfolioForm = ({ open, onClose, initialValues, onSubmit, loading }) => {
  const [formData, setFormData] = useState(
    initialValues || { name: '', description: '', riskLevel: 'medium' }
  );
  const [errors, setErrors] = useState({});

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    
    // Simple validation
    const newErrors = {};
    if (!formData.name.trim()) newErrors.name = 'Name is required';
    if (!formData.riskLevel) newErrors.riskLevel = 'Risk level is required';
    
    if (Object.keys(newErrors).length > 0) {
      setErrors(newErrors);
      return;
    }
    
    onSubmit(formData);
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
      <DialogTitle>
        {initialValues ? 'Edit Portfolio' : 'Create New Portfolio'}
      </DialogTitle>
      <form onSubmit={handleSubmit}>
        <DialogContent>
          <Grid container spacing={2}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Portfolio Name"
                name="name"
                value={formData.name}
                onChange={handleChange}
                error={!!errors.name}
                helperText={errors.name}
                margin="normal"
                required
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Description"
                name="description"
                value={formData.description}
                onChange={handleChange}
                margin="normal"
                multiline
                rows={3}
              />
            </Grid>
            <Grid item xs={12}>
              <TextField
                select
                fullWidth
                label="Risk Level"
                name="riskLevel"
                value={formData.riskLevel}
                onChange={handleChange}
                error={!!errors.riskLevel}
                helperText={errors.riskLevel}
                margin="normal"
                required
              >
                <MenuItem value="low">Low Risk</MenuItem>
                <MenuItem value="medium">Medium Risk</MenuItem>
                <MenuItem value="high">High Risk</MenuItem>
              </TextField>
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions sx={{ p: 3, pt: 0 }}>
          <Button onClick={onClose} disabled={loading}>
            Cancel
          </Button>
          <Button 
            type="submit" 
            variant="contained" 
            color="primary"
            disabled={loading}
            startIcon={loading ? <CircularProgress size={20} /> : null}
          >
            {initialValues ? 'Update' : 'Create'} Portfolio
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
};

// Portfolio card component
const PortfolioCard = ({ portfolio, onEdit, onDelete, onView }) => {
  const theme = useTheme();
  
  return (
    <Card sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <CardContent sx={{ flexGrow: 1 }}>
        <Box display="flex" justifyContent="space-between" alignItems="flex-start" mb={2}>
          <Typography variant="h6" component="h3" gutterBottom>
            {portfolio.name}
          </Typography>
          <Box>
            <Tooltip title="Edit">
              <IconButton size="small" onClick={() => onEdit(portfolio)}>
                <EditIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <Tooltip title="Delete">
              <IconButton size="small" onClick={() => onDelete(portfolio.id)}>
                <DeleteIcon fontSize="small" color="error" />
              </IconButton>
            </Tooltip>
          </Box>
        </Box>
        
        <Typography variant="body2" color="textSecondary" paragraph>
          {portfolio.description || 'No description provided.'}
        </Typography>
        
        <Box display="flex" alignItems="center" mb={1}>
          <PortfolioIcon color="action" fontSize="small" sx={{ mr: 1 }} />
          <Typography variant="body2" color="textSecondary">
            Value: <strong>{formatCurrency(portfolio.value || 0)}</strong>
          </Typography>
        </Box>
        
        <Box display="flex" alignItems="center" mb={1}>
          <MoneyIcon 
            color={portfolio.profit >= 0 ? 'success' : 'error'} 
            fontSize="small" 
            sx={{ mr: 1 }}
          />
          <Typography 
            variant="body2" 
            color={portfolio.profit >= 0 ? 'success.main' : 'error.main'}
          >
            P&L: <strong>{formatCurrency(portfolio.profit || 0)}</strong> (
            {formatPercentage(portfolio.profitPercent || 0)})
          </Typography>
        </Box>
        
        <Box display="flex" alignItems="center">
          {portfolio.profit >= 0 ? (
            <TrendIcon color="success" fontSize="small" sx={{ mr: 1 }} />
          ) : (
            <DownTrendIcon color="error" fontSize="small" sx={{ mr: 1 }} />
          )}
          <Typography variant="caption" color="textSecondary">
            {portfolio.riskLevel ? portfolio.riskLevel.charAt(0).toUpperCase() + portfolio.riskLevel.slice(1) : 'Medium'} Risk
          </Typography>
        </Box>
      </CardContent>
      <CardActions sx={{ p: 2, pt: 0 }}>
        <Button 
          size="small" 
          color="primary" 
          onClick={() => onView(portfolio.id)}
          startIcon={<ChartIcon />}
        >
          View Details
        </Button>
      </CardActions>
    </Card>
  );
};

// Main Portfolio Page Component
const PortfolioPage = () => {
  const navigate = useNavigate();
  const [isFormOpen, setIsFormOpen] = useState(false);
  const [editingPortfolio, setEditingPortfolio] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  
  // Use our custom hooks
  const { 
    portfolios, 
    currentPortfolio, 
    loading, 
    error, 
    getPortfolios, 
    addPortfolio, 
    editPortfolio, 
    removePortfolio 
  } = usePortfolio();
  
  // Fetch portfolios on component mount
  useEffect(() => {
    getPortfolios();
  }, [getPortfolios]);
  
  // Handle form submission (create/update)
  const handleSubmit = async (formData) => {
    try {
      if (editingPortfolio) {
        await editPortfolio(editingPortfolio.id, formData);
      } else {
        await addPortfolio(formData);
      }
      setIsFormOpen(false);
      setEditingPortfolio(null);
    } catch (error) {
      console.error('Error saving portfolio:', error);
    }
  };
  
  // Handle edit button click
  const handleEdit = (portfolio) => {
    setEditingPortfolio(portfolio);
    setIsFormOpen(true);
  };
  
  // Handle delete button click
  const handleDeleteClick = (portfolioId) => {
    setDeleteConfirm(portfolioId);
  };
  
  // Confirm delete
  const confirmDelete = async () => {
    if (!deleteConfirm) return;
    
    try {
      await removePortfolio(deleteConfirm);
      setDeleteConfirm(null);
    } catch (error) {
      console.error('Error deleting portfolio:', error);
    }
  };
  
  // View portfolio details
  const viewPortfolio = (portfolioId) => {
    navigate(`/portfolio/${portfolioId}`);
  };
  
  // Columns for the DataGrid
  const columns = [
    { 
      field: 'name', 
      headerName: 'Portfolio', 
      flex: 1,
      renderCell: (params) => (
        <Box>
          <Typography variant="body2" fontWeight="medium">
            {params.value}
          </Typography>
          <Typography variant="caption" color="textSecondary">
            {params.row.description || 'No description'}
          </Typography>
        </Box>
      )
    },
    { 
      field: 'value', 
      headerName: 'Value', 
      width: 150,
      valueFormatter: (params) => formatCurrency(params.value || 0)
    },
    { 
      field: 'profit', 
      headerName: 'P&L', 
      width: 180,
      renderCell: (params) => (
        <Box>
          <Typography 
            variant="body2" 
            color={params.row.profit >= 0 ? 'success.main' : 'error.main'}
          >
            {formatCurrency(params.row.profit || 0)} ({formatPercentage(params.row.profitPercent || 0)})
          </Typography>
        </Box>
      )
    },
    { 
      field: 'riskLevel', 
      headerName: 'Risk', 
      width: 120,
      valueFormatter: (params) => 
        params.value ? params.value.charAt(0).toUpperCase() + params.value.slice(1) : 'Medium'
    },
    {
      field: 'actions',
      headerName: 'Actions',
      width: 150,
      sortable: false,
      renderCell: (params) => (
        <Box>
          <Tooltip title="Edit">
            <IconButton size="small" onClick={() => handleEdit(params.row)}>
              <EditIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="Delete">
            <IconButton 
              size="small" 
              onClick={() => handleDeleteClick(params.row.id)}
              color="error"
            >
              <DeleteIcon fontSize="small" />
            </IconButton>
          </Tooltip>
          <Tooltip title="View Details">
            <IconButton 
              size="small" 
              onClick={() => viewPortfolio(params.row.id)}
              color="primary"
            >
              <ChartIcon fontSize="small" />
            </IconButton>
          </Tooltip>
        </Box>
      ),
    },
  ];
  
  // Mock data for demonstration - replace with actual data from your API
  const mockPortfolios = [
    { 
      id: 1, 
      name: 'Growth Portfolio', 
      description: 'High growth tech stocks', 
      value: 25000, 
      profit: 5320, 
      profitPercent: 27.05,
      riskLevel: 'high',
      createdAt: '2023-01-15'
    },
    { 
      id: 2, 
      name: 'Dividend Portfolio', 
      description: 'Stable dividend paying stocks', 
      value: 18000, 
      profit: 1200, 
      profitPercent: 7.14,
      riskLevel: 'low',
      createdAt: '2023-02-20'
    },
    { 
      id: 3, 
      name: 'Balanced', 
      description: 'Mix of growth and income', 
      value: 35000, 
      profit: 2450, 
      profitPercent: 7.53,
      riskLevel: 'medium',
      createdAt: '2023-03-10'
    },
  ];
  
  // Use mock data if no portfolios are loaded
  const displayPortfolios = portfolios.length > 0 ? portfolios : mockPortfolios;

  return (
    <Box sx={{ flexGrow: 1 }}>
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1">
          My Portfolios
        </Typography>
        <Button
          variant="contained"
          color="primary"
          startIcon={<AddIcon />}
          onClick={() => {
            setEditingPortfolio(null);
            setIsFormOpen(true);
          }}
        >
          New Portfolio
        </Button>
      </Box>
      
      {error && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {error}
        </Alert>
      )}
      
      {/* Portfolio Grid View (for larger screens) */}
      <Box sx={{ display: { xs: 'none', md: 'block' }, mb: 4 }}>
        <Grid container spacing={3}>
          {loading ? (
            <Grid item xs={12}>
              <Box display="flex" justifyContent="center" p={4}>
                <CircularProgress />
              </Box>
            </Grid>
          ) : displayPortfolios.length > 0 ? (
            displayPortfolios.map((portfolio) => (
              <Grid item xs={12} md={6} lg={4} key={portfolio.id}>
                <PortfolioCard
                  portfolio={portfolio}
                  onEdit={handleEdit}
                  onDelete={handleDeleteClick}
                  onView={viewPortfolio}
                />
              </Grid>
            ))
          ) : (
            <Grid item xs={12}>
              <Paper sx={{ p: 3, textAlign: 'center' }}>
                <Typography variant="body1" color="textSecondary">
                  No portfolios found. Create your first portfolio to get started.
                </Typography>
              </Paper>
            </Grid>
          )}
        </Grid>
      </Box>
      
      {/* Table View (for smaller screens) */}
      <Box sx={{ display: { xs: 'block', md: 'none' }, height: 500, width: '100%' }}>
        <DataGrid
          rows={displayPortfolios}
          columns={columns.filter(col => col.field !== 'actions')}
          pageSize={5}
          rowsPerPageOptions={[5, 10, 20]}
          disableSelectionOnClick
          loading={loading}
          onRowClick={(params) => viewPortfolio(params.row.id)}
          sx={{
            '& .MuiDataGrid-cell:hover': {
              cursor: 'pointer',
            },
          }}
        />
      </Box>
      
      {/* Portfolio Form Modal */}
      <PortfolioForm
        open={isFormOpen}
        onClose={() => {
          setIsFormOpen(false);
          setEditingPortfolio(null);
        }}
        initialValues={editingPortfolio}
        onSubmit={handleSubmit}
        loading={loading}
      />
      
      {/* Delete Confirmation Dialog */}
      <Dialog
        open={!!deleteConfirm}
        onClose={() => setDeleteConfirm(null)}
        maxWidth="xs"
        fullWidth
      >
        <DialogTitle>Delete Portfolio</DialogTitle>
        <DialogContent>
          <Typography>
            Are you sure you want to delete this portfolio? This action cannot be undone.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeleteConfirm(null)} disabled={loading}>
            Cancel
          </Button>
          <Button 
            onClick={confirmDelete} 
            color="error"
            variant="contained"
            disabled={loading}
            startIcon={loading ? <CircularProgress size={20} /> : null}
          >
            Delete
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default PortfolioPage;
