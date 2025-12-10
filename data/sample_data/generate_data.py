"""Generate sample data for IntelliScore AI"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
from faker import Faker

fake = Faker()
np.random.seed(42)

class DataGenerator:
    def generate_partners(self, n=50):
        """Generate partner data"""
        tiers = ['Bronze', 'Silver', 'Gold', 'Platinum']
        regions = ['North', 'South', 'East', 'West', 'Central']
        
        partners = []
        for i in range(n):
            partners.append({
                'partner_id': f'PART_{i:04d}',
                'name': fake.company(),
                'tier': np.random.choice(tiers, p=[0.4, 0.3, 0.2, 0.1]),
                'region': random.choice(regions),
                'email': fake.company_email(),
                'joined_date': (datetime.now() - timedelta(days=random.randint(30, 1095))).strftime('%Y-%m-%d'),
                'status': 'Active'
            })
        return pd.DataFrame(partners)
    
    def generate_products(self):
        """Generate product catalog"""
        products = [
            {'product_id': 'PROD_001', 'name': 'Savings Account', 'category': 'Deposits', 
             'commission_rate': 0.02, 'avg_value': 5000},
            {'product_id': 'PROD_002', 'name': 'Credit Card', 'category': 'Cards', 
             'commission_rate': 0.03, 'avg_value': 2500},
            {'product_id': 'PROD_003', 'name': 'Personal Loan', 'category': 'Loans', 
             'commission_rate': 0.05, 'avg_value': 50000},
            {'product_id': 'PROD_004', 'name': 'Business Loan', 'category': 'Loans', 
             'commission_rate': 0.06, 'avg_value': 250000},
            {'product_id': 'PROD_005', 'name': 'Investment Account', 'category': 'Investments', 
             'commission_rate': 0.045, 'avg_value': 100000},
        ]
        return pd.DataFrame(products)
    
    def generate_referrals(self, partners_df, products_df, n=1000):
        """Generate referral data"""
        statuses = ['Submitted', 'Contacted', 'Qualified', 'Proposal', 'Won', 'Lost']
        
        referrals = []
        for i in range(n):
            partner = partners_df.sample(1).iloc[0]
            product = products_df.sample(1).iloc[0]
            
            # Status based on partner tier
            tier_success = {'Platinum': 0.25, 'Gold': 0.18, 'Silver': 0.12, 'Bronze': 0.08}
            success_rate = tier_success[partner['tier']]
            status = 'Won' if random.random() < success_rate else random.choice(statuses)
            
            # Generate realistic values
            deal_value = product['avg_value'] * np.random.lognormal(0, 0.5)
            credit_score = np.clip(np.random.normal(680, 80), 300, 850)
            response_time = np.random.exponential(24 if partner['tier'] in ['Gold', 'Platinum'] else 48)
            docs_complete = np.random.beta(8, 2) if partner['tier'] in ['Gold', 'Platinum'] else np.random.beta(5, 3)
            
            referrals.append({
                'referral_id': f'REF_{i:06d}',
                'partner_id': partner['partner_id'],
                'partner_name': partner['name'],
                'partner_tier': partner['tier'],
                'partner_region': partner['region'],
                'product_id': product['product_id'],
                'product_name': product['name'],
                'product_category': product['category'],
                'client_name': fake.name(),
                'client_email': fake.email(),
                'client_credit_score': round(credit_score, 0),
                'client_income_level': random.choice(['Low', 'Medium', 'High', 'Very High']),
                'deal_value': round(deal_value, 2),
                'commission_rate': product['commission_rate'],
                'commission_earned': round(deal_value * product['commission_rate'], 2) if status == 'Won' else 0,
                'status': status,
                'submitted_date': (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d'),
                'response_time_hours': round(response_time, 2),
                'documentation_completeness': round(docs_complete, 4)
            })
        
        return pd.DataFrame(referrals)
    
    def generate_all(self):
        """Generate complete dataset"""
        print("Generating data...")
        partners = self.generate_partners(50)
        products = self.generate_products()
        referrals = self.generate_referrals(partners, products, 1000)
        
        # Save
        partners.to_csv('data/raw/bi/partners.csv', index=False)
        products.to_csv('data/raw/bi/products.csv', index=False)
        referrals.to_csv('data/raw/bi/referrals.csv', index=False)
        
        print(f"✅ Generated:")
        print(f"   Partners: {len(partners)}")
        print(f"   Products: {len(products)}")
        print(f"   Referrals: {len(referrals)}")
        print(f"   Conversion Rate: {(referrals['status']=='Won').mean()*100:.2f}%")

if __name__ == "__main__":
    gen = DataGenerator()
    gen.generate_all()
