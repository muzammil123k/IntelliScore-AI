# ===================================================================
# BI ENGINE SERVICE - COMPLETE IMPLEMENTATION
# File: services/bi-engine/app/main.py
# ===================================================================

"""
Business Intelligence Engine
Natural Language Query Interface for Referral Analytics
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import pandas as pd
import time
from datetime import datetime, timedelta
import logging
import re

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="IntelliScore BI Engine",
    description="Natural Language Business Intelligence API",
    version="1.0.0"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===================================================================
# DATA MODELS
# ===================================================================

class NLQuery(BaseModel):
    query: str = Field(..., description="Natural language question")
    context: Optional[str] = Field(None, description="Additional context")

class QueryResult(BaseModel):
    query: str
    interpretation: Dict
    result: Any
    visualization_hint: Optional[str] = None
    execution_time: float
    record_count: int
    timestamp: str

# ===================================================================
# NATURAL LANGUAGE QUERY ENGINE
# ===================================================================

class NLQueryEngine:
    """Convert natural language to pandas operations"""
    
    def __init__(self):
        self.aggregation_keywords = {
            'total': 'sum',
            'sum': 'sum',
            'average': 'mean',
            'avg': 'mean',
            'mean': 'mean',
            'count': 'count',
            'number of': 'count',
            'how many': 'count',
            'maximum': 'max',
            'max': 'max',
            'highest': 'max',
            'minimum': 'min',
            'min': 'min',
            'lowest': 'min'
        }
        
        self.time_keywords = {
            'today': 0,
            'yesterday': 1,
            'this week': 7,
            'last week': 14,
            'this month': 30,
            'last month': 60,
            'this quarter': 90,
            'last quarter': 180,
            'this year': 365
        }
    
    def parse_query(self, query: str) -> Dict:
        """Parse natural language query"""
        query_lower = query.lower()
        
        # Determine aggregation
        agg_func = None
        for keyword, func in self.aggregation_keywords.items():
            if keyword in query_lower:
                agg_func = func
                break
        
        # Determine metric
        metric = self._extract_metric(query_lower)
        
        # Determine grouping
        group_by = self._extract_group_by(query_lower)
        
        # Determine filters
        filters = self._extract_filters(query_lower)
        
        # Determine ordering
        order = self._extract_order(query_lower)
        
        # Determine limit
        limit = self._extract_limit(query_lower)
        
        return {
            'aggregation': agg_func,
            'metric': metric,
            'group_by': group_by,
            'filters': filters,
            'order': order,
            'limit': limit
        }
    
    def _extract_metric(self, query: str) -> str:
        """Extract the metric to analyze"""
        if any(word in query for word in ['revenue', 'value', 'money', 'amount']):
            return 'deal_value'
        elif 'commission' in query:
            return 'commission_earned'
        elif 'credit score' in query:
            return 'client_credit_score'
        elif 'response time' in query:
            return 'response_time_hours'
        else:
            return 'referral_id'
    
    def _extract_group_by(self, query: str) -> Optional[str]:
        """Extract grouping dimension"""
        if 'by partner' in query or 'per partner' in query:
            if 'tier' in query:
                return 'partner_tier'
            else:
                return 'partner_name'
        elif 'by region' in query or 'per region' in query:
            return 'partner_region'
        elif 'by product' in query or 'per product' in query:
            if 'category' in query:
                return 'product_category'
            else:
                return 'product_name'
        elif 'by status' in query:
            return 'status'
        elif 'by tier' in query:
            return 'partner_tier'
        return None
    
    def _extract_filters(self, query: str) -> Dict:
        """Extract WHERE conditions"""
        filters = {}
        
        # Time filters
        for keyword, days in self.time_keywords.items():
            if keyword in query:
                cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
                filters['submitted_date'] = {'$gte': cutoff_date}
                break
        
        # Status filters
        statuses = ['won', 'lost', 'submitted', 'qualified', 'rejected', 'proposal']
        for status in statuses:
            if status in query:
                filters['status'] = status.capitalize()
        
        # Tier filters
        tiers = ['bronze', 'silver', 'gold', 'platinum']
        for tier in tiers:
            if tier in query:
                filters['partner_tier'] = tier.capitalize()
        
        return filters
    
    def _extract_order(self, query: str) -> Optional[str]:
        """Extract ordering"""
        if any(word in query for word in ['top', 'best', 'highest']):
            return 'desc'
        elif any(word in query for word in ['bottom', 'worst', 'lowest']):
            return 'asc'
        return None
    
    def _extract_limit(self, query: str) -> Optional[int]:
        """Extract result limit"""
        numbers = re.findall(r'\b(\d+)\b', query)
        if numbers and any(word in query for word in ['top', 'bottom', 'first', 'last']):
            return int(numbers[0])
        elif 'top' in query or 'bottom' in query:
            return 10
        return None
    
    def execute_query(self, query_components: Dict, df: pd.DataFrame) -> pd.DataFrame:
        """Execute parsed query on DataFrame"""
        result = df.copy()
        
        # Apply filters
        if query_components['filters']:
            for column, condition in query_components['filters'].items():
                if isinstance(condition, dict):
                    for op, value in condition.items():
                        if op == '$gte':
                            result = result[result[column] >= value]
                else:
                    result = result[result[column] == condition]
        
        # Apply aggregation
        if query_components['aggregation'] and query_components['group_by']:
            metric = query_components['metric']
            group = query_components['group_by']
            agg = query_components['aggregation']
            
            if agg == 'sum':
                result = result.groupby(group)[metric].sum().reset_index()
                result.columns = [group, f'total_{metric}']
            elif agg == 'mean':
                result = result.groupby(group)[metric].mean().reset_index()
                result.columns = [group, f'avg_{metric}']
            elif agg == 'count':
                result = result.groupby(group).size().reset_index()
                result.columns = [group, 'count']
            elif agg == 'max':
                result = result.groupby(group)[metric].max().reset_index()
                result.columns = [group, f'max_{metric}']
            elif agg == 'min':
                result = result.groupby(group)[metric].min().reset_index()
                result.columns = [group, f'min_{metric}']
        
        elif query_components['aggregation']:
            # Aggregation without grouping
            metric = query_components['metric']
            agg = query_components['aggregation']
            
            if agg == 'sum':
                value = result[metric].sum()
            elif agg == 'mean':
                value = result[metric].mean()
            elif agg == 'count':
                value = len(result)
            elif agg == 'max':
                value = result[metric].max()
            elif agg == 'min':
                value = result[metric].min()
            
            result = pd.DataFrame([{
                'metric': metric,
                'aggregation': agg,
                'value': value
            }])
        
        # Apply ordering
        if query_components['order'] and len(result.columns) > 1:
            sort_col = result.columns[1] if len(result.columns) > 1 else result.columns[0]
            ascending = query_components['order'] == 'asc'
            result = result.sort_values(by=sort_col, ascending=ascending)
        
        # Apply limit
        if query_components['limit']:
            result = result.head(query_components['limit'])
        
        return result

# ===================================================================
# GLOBAL DATA STORE
# ===================================================================

data_cache = {}
query_engine = NLQueryEngine()

# ===================================================================
# API ENDPOINTS
# ===================================================================

@app.on_event("startup")
async def load_data():
    """Load data on startup"""
    global data_cache
    try:
        data_cache['referrals'] = pd.read_csv('data/raw/bi/referrals.csv')
        data_cache['partners'] = pd.read_csv('data/raw/bi/partners.csv')
        data_cache['products'] = pd.read_csv('data/raw/bi/products.csv')
        
        logger.info(f"✅ Loaded {len(data_cache['referrals'])} referrals, "
                   f"{len(data_cache['partners'])} partners, "
                   f"{len(data_cache['products'])} products")
    except Exception as e:
        logger.error(f"❌ Error loading data: {str(e)}")

@app.get("/")
async def root():
    return {
        "service": "IntelliScore BI Engine",
        "status": "active",
        "version": "1.0.0"
    }

@app.post("/api/v1/query", response_model=QueryResult)
async def execute_nl_query(nl_query: NLQuery):
    """Execute natural language query"""
    start_time = time.time()
    
    try:
        query = nl_query.query
        logger.info(f"Processing query: {query}")
        
        # Parse query
        components = query_engine.parse_query(query)
        
        # Execute on referrals data (primary table)
        result_df = query_engine.execute_query(components, data_cache['referrals'])
        
        # Convert to dict
        result_data = result_df.to_dict(orient='records')
        
        # Determine visualization hint
        viz_hint = None
        if components['group_by']:
            viz_hint = 'bar_chart'
        elif components['aggregation'] and not components['group_by']:
            viz_hint = 'metric_card'
        
        execution_time = time.time() - start_time
        
        return QueryResult(
            query=query,
            interpretation=components,
            result=result_data,
            visualization_hint=viz_hint,
            execution_time=round(execution_time, 4),
            record_count=len(result_df),
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/summary")
async def get_summary():
    """Get data summary statistics"""
    referrals = data_cache['referrals']
    
    return {
        "total_referrals": len(referrals),
        "total_revenue": float(referrals['deal_value'].sum()),
        "total_commission": float(referrals['commission_earned'].sum()),
        "avg_deal_value": float(referrals['deal_value'].mean()),
        "conversion_rate": float((referrals['status'] == 'Won').mean()),
        "status_breakdown": referrals['status'].value_counts().to_dict(),
        "tier_breakdown": referrals['partner_tier'].value_counts().to_dict()
    }

@app.get("/api/v1/examples")
async def get_examples():
    """Get example queries"""
    return {
        "examples": [
            "What is the total revenue this month?",
            "Show me top 5 partners by commission earned",
            "How many referrals were won this quarter?",
            "What is the average deal value by partner tier?",
            "Show me revenue by product category",
            "Which region has the highest conversion rate?"
        ]
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "data_loaded": bool(data_cache),
        "tables": list(data_cache.keys())
    }

# ===================================================================
# RUN SERVER
# ===================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)