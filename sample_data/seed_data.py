"""
Sample Data Seeder for Enterprise Chatbot

This script populates DynamoDB tables with sample data for testing
the Bedrock Agent chatbot.

Usage:
    python seed_data.py --region us-east-1 --project bedrock-enterprise-chatbot
"""

import argparse
import boto3
from datetime import datetime, timedelta
from decimal import Decimal
import random
import uuid


def create_sample_customers():
    """Generate sample customer data."""
    return [
        {
            'customer_id': 'CUST-001',
            'name': 'John Smith',
            'email': 'john.smith@example.com',
            'phone': '+1-555-0101',
            'account_type': 'Enterprise',
            'balance': Decimal('15000.00'),
            'credit_limit': Decimal('50000.00'),
            'currency': 'USD',
            'status': 'active',
            'created_at': '2023-01-15T10:30:00Z',
            'last_updated': datetime.utcnow().isoformat(),
            'address': {
                'street': '123 Business Ave',
                'city': 'San Francisco',
                'state': 'CA',
                'zip': '94102',
                'country': 'USA'
            },
            'preferences': {
                'notifications': True,
                'newsletter': True,
                'two_factor': True
            }
        },
        {
            'customer_id': 'CUST-002',
            'name': 'Sarah Johnson',
            'email': 'sarah.johnson@techcorp.com',
            'phone': '+1-555-0102',
            'account_type': 'Professional',
            'balance': Decimal('2500.00'),
            'credit_limit': Decimal('10000.00'),
            'currency': 'USD',
            'status': 'active',
            'created_at': '2023-03-22T14:45:00Z',
            'last_updated': datetime.utcnow().isoformat(),
            'address': {
                'street': '456 Tech Lane',
                'city': 'Austin',
                'state': 'TX',
                'zip': '78701',
                'country': 'USA'
            },
            'preferences': {
                'notifications': True,
                'newsletter': False,
                'two_factor': True
            }
        },
        {
            'customer_id': 'CUST-003',
            'name': 'Michael Chen',
            'email': 'mchen@startup.io',
            'phone': '+1-555-0103',
            'account_type': 'Starter',
            'balance': Decimal('450.00'),
            'credit_limit': Decimal('1000.00'),
            'currency': 'USD',
            'status': 'active',
            'created_at': '2024-01-10T09:00:00Z',
            'last_updated': datetime.utcnow().isoformat(),
            'address': {
                'street': '789 Innovation Blvd',
                'city': 'Seattle',
                'state': 'WA',
                'zip': '98101',
                'country': 'USA'
            },
            'preferences': {
                'notifications': True,
                'newsletter': True,
                'two_factor': False
            }
        },
        {
            'customer_id': 'CUST-004',
            'name': 'Emily Williams',
            'email': 'emily.w@enterprise.com',
            'phone': '+1-555-0104',
            'account_type': 'Enterprise',
            'balance': Decimal('75000.00'),
            'credit_limit': Decimal('100000.00'),
            'currency': 'USD',
            'status': 'active',
            'created_at': '2022-06-01T11:15:00Z',
            'last_updated': datetime.utcnow().isoformat(),
            'address': {
                'street': '321 Corporate Plaza',
                'city': 'New York',
                'state': 'NY',
                'zip': '10001',
                'country': 'USA'
            },
            'preferences': {
                'notifications': True,
                'newsletter': True,
                'two_factor': True
            }
        },
        {
            'customer_id': 'CUST-005',
            'name': 'David Brown',
            'email': 'dbrown@consultants.com',
            'phone': '+1-555-0105',
            'account_type': 'Professional',
            'balance': Decimal('8750.00'),
            'credit_limit': Decimal('25000.00'),
            'currency': 'USD',
            'status': 'suspended',
            'created_at': '2023-08-20T16:30:00Z',
            'last_updated': datetime.utcnow().isoformat(),
            'address': {
                'street': '567 Advisory St',
                'city': 'Chicago',
                'state': 'IL',
                'zip': '60601',
                'country': 'USA'
            },
            'preferences': {
                'notifications': False,
                'newsletter': False,
                'two_factor': True
            }
        }
    ]


def create_sample_transactions(customer_ids):
    """Generate sample transaction data for customers."""
    transactions = []
    transaction_types = ['credit', 'debit']
    descriptions = {
        'credit': [
            'Payment received',
            'Refund processed',
            'Credit adjustment',
            'Promotional credit',
            'Referral bonus'
        ],
        'debit': [
            'Monthly subscription',
            'API overage charges',
            'Add-on service',
            'Storage upgrade',
            'Support plan'
        ]
    }
    statuses = ['completed', 'pending', 'completed', 'completed']  # Mostly completed

    for customer_id in customer_ids:
        # Generate 10-20 transactions per customer
        num_transactions = random.randint(10, 20)

        for i in range(num_transactions):
            trans_type = random.choice(transaction_types)
            days_ago = random.randint(0, 90)
            trans_date = datetime.utcnow() - timedelta(days=days_ago)

            transaction = {
                'customer_id': customer_id,
                'transaction_id': f"TXN-{uuid.uuid4().hex[:12].upper()}",
                'transaction_date': trans_date.isoformat(),
                'transaction_type': trans_type,
                'amount': Decimal(str(round(random.uniform(10, 500), 2))),
                'description': random.choice(descriptions[trans_type]),
                'status': random.choice(statuses),
                'created_at': trans_date.isoformat()
            }
            transactions.append(transaction)

    return transactions


def seed_dynamodb(region, project_name):
    """Seed DynamoDB tables with sample data."""
    dynamodb = boto3.resource('dynamodb', region_name=region)

    # Table names
    customers_table_name = f"{project_name}-customer-accounts"
    transactions_table_name = f"{project_name}-transactions"

    print(f"Seeding data to region: {region}")
    print(f"Customers table: {customers_table_name}")
    print(f"Transactions table: {transactions_table_name}")

    # Get table references
    try:
        customers_table = dynamodb.Table(customers_table_name)
        transactions_table = dynamodb.Table(transactions_table_name)

        # Verify tables exist
        customers_table.load()
        transactions_table.load()
    except Exception as e:
        print(f"Error: Could not access tables. Make sure Terraform has been applied.")
        print(f"Details: {str(e)}")
        return

    # Seed customers
    print("\nSeeding customer data...")
    customers = create_sample_customers()
    customer_ids = []

    for customer in customers:
        try:
            customers_table.put_item(Item=customer)
            customer_ids.append(customer['customer_id'])
            print(f"  Added customer: {customer['customer_id']} - {customer['name']}")
        except Exception as e:
            print(f"  Error adding customer {customer['customer_id']}: {str(e)}")

    # Seed transactions
    print("\nSeeding transaction data...")
    transactions = create_sample_transactions(customer_ids)

    with transactions_table.batch_writer() as batch:
        for transaction in transactions:
            try:
                batch.put_item(Item=transaction)
            except Exception as e:
                print(f"  Error adding transaction: {str(e)}")

    print(f"  Added {len(transactions)} transactions")

    print("\n✓ Sample data seeding complete!")
    print(f"  - {len(customers)} customers")
    print(f"  - {len(transactions)} transactions")


def main():
    parser = argparse.ArgumentParser(description='Seed sample data for Bedrock Enterprise Chatbot')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--project', default='bedrock-enterprise-chatbot', help='Project name prefix')

    args = parser.parse_args()
    seed_dynamodb(args.region, args.project)


if __name__ == '__main__':
    main()
