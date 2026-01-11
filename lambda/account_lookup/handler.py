"""
Account Lookup Lambda Function for Bedrock Agent

This Lambda function handles account-related queries from the Bedrock Agent,
including balance lookups, transaction history, and account information.
"""

import json
import os
import logging
from datetime import datetime, timedelta
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')

# Get table names from environment variables
CUSTOMER_ACCOUNTS_TABLE = os.environ.get('CUSTOMER_ACCOUNTS_TABLE')
TRANSACTIONS_TABLE = os.environ.get('TRANSACTIONS_TABLE')


class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal types from DynamoDB."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def get_customer_by_id(customer_id: str) -> dict:
    """Retrieve customer information by customer ID."""
    table = dynamodb.Table(CUSTOMER_ACCOUNTS_TABLE)

    try:
        response = table.get_item(Key={'customer_id': customer_id})
        return response.get('Item')
    except Exception as e:
        logger.error(f"Error fetching customer {customer_id}: {str(e)}")
        raise


def get_customer_by_email(email: str) -> dict:
    """Retrieve customer information by email address."""
    table = dynamodb.Table(CUSTOMER_ACCOUNTS_TABLE)

    try:
        response = table.query(
            IndexName='email-index',
            KeyConditionExpression=Key('email').eq(email)
        )
        items = response.get('Items', [])
        return items[0] if items else None
    except Exception as e:
        logger.error(f"Error fetching customer by email {email}: {str(e)}")
        raise


def get_account_balance(customer_id: str) -> dict:
    """Get the current account balance for a customer."""
    customer = get_customer_by_id(customer_id)

    if not customer:
        return {
            'success': False,
            'error': f'Customer with ID {customer_id} not found'
        }

    return {
        'success': True,
        'customer_id': customer_id,
        'customer_name': customer.get('name', 'Unknown'),
        'account_type': customer.get('account_type', 'Unknown'),
        'current_balance': float(customer.get('balance', 0)),
        'currency': customer.get('currency', 'USD'),
        'last_updated': customer.get('last_updated', 'Unknown')
    }


def get_transaction_history(customer_id: str, days: int = 30, limit: int = 10) -> dict:
    """Get recent transaction history for a customer."""
    table = dynamodb.Table(TRANSACTIONS_TABLE)

    # Calculate date range
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)

    try:
        response = table.query(
            IndexName='date-index',
            KeyConditionExpression=Key('customer_id').eq(customer_id) &
                                   Key('transaction_date').between(
                                       start_date.isoformat(),
                                       end_date.isoformat()
                                   ),
            ScanIndexForward=False,  # Most recent first
            Limit=limit
        )

        transactions = response.get('Items', [])

        return {
            'success': True,
            'customer_id': customer_id,
            'transaction_count': len(transactions),
            'period_days': days,
            'transactions': [
                {
                    'transaction_id': t.get('transaction_id'),
                    'date': t.get('transaction_date'),
                    'type': t.get('transaction_type'),
                    'amount': float(t.get('amount', 0)),
                    'description': t.get('description'),
                    'status': t.get('status')
                }
                for t in transactions
            ]
        }
    except Exception as e:
        logger.error(f"Error fetching transactions for {customer_id}: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def get_account_summary(customer_id: str) -> dict:
    """Get a comprehensive account summary including balance and recent activity."""
    customer = get_customer_by_id(customer_id)

    if not customer:
        return {
            'success': False,
            'error': f'Customer with ID {customer_id} not found'
        }

    # Get recent transactions
    transactions = get_transaction_history(customer_id, days=30, limit=5)

    # Calculate spending summary
    total_credits = sum(
        t['amount'] for t in transactions.get('transactions', [])
        if t.get('type') == 'credit'
    )
    total_debits = sum(
        t['amount'] for t in transactions.get('transactions', [])
        if t.get('type') == 'debit'
    )

    return {
        'success': True,
        'customer_id': customer_id,
        'customer_name': customer.get('name'),
        'email': customer.get('email'),
        'account_type': customer.get('account_type'),
        'account_status': customer.get('status', 'active'),
        'current_balance': float(customer.get('balance', 0)),
        'currency': customer.get('currency', 'USD'),
        'credit_limit': float(customer.get('credit_limit', 0)),
        'available_credit': float(customer.get('credit_limit', 0)) - float(customer.get('balance', 0)),
        'last_30_days': {
            'total_credits': total_credits,
            'total_debits': total_debits,
            'net_change': total_credits - total_debits
        },
        'recent_transactions': transactions.get('transactions', [])[:3],
        'member_since': customer.get('created_at')
    }


def lambda_handler(event, context):
    """
    Main Lambda handler for Bedrock Agent action group.

    Expected event format from Bedrock Agent:
    {
        "messageVersion": "1.0",
        "agent": {...},
        "inputText": "...",
        "sessionId": "...",
        "actionGroup": "...",
        "apiPath": "/getBalance",
        "httpMethod": "GET",
        "parameters": [
            {"name": "customer_id", "value": "..."}
        ]
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")

    # Extract action details
    action_group = event.get('actionGroup', '')
    api_path = event.get('apiPath', '')
    http_method = event.get('httpMethod', 'GET')
    parameters = {p['name']: p['value'] for p in event.get('parameters', [])}

    # Also check for requestBody (for POST requests)
    request_body = event.get('requestBody', {})
    if request_body and 'content' in request_body:
        body_content = request_body.get('content', {})
        if 'application/json' in body_content:
            body_props = body_content['application/json'].get('properties', [])
            for prop in body_props:
                parameters[prop['name']] = prop['value']

    logger.info(f"Action: {api_path}, Method: {http_method}, Parameters: {parameters}")

    response_body = {}

    try:
        # Route to appropriate handler based on API path
        if api_path == '/getBalance':
            customer_id = parameters.get('customer_id')
            if not customer_id:
                response_body = {'error': 'customer_id is required'}
            else:
                response_body = get_account_balance(customer_id)

        elif api_path == '/getTransactions':
            customer_id = parameters.get('customer_id')
            days = int(parameters.get('days', 30))
            limit = int(parameters.get('limit', 10))

            if not customer_id:
                response_body = {'error': 'customer_id is required'}
            else:
                response_body = get_transaction_history(customer_id, days, limit)

        elif api_path == '/getAccountSummary':
            customer_id = parameters.get('customer_id')
            if not customer_id:
                response_body = {'error': 'customer_id is required'}
            else:
                response_body = get_account_summary(customer_id)

        elif api_path == '/lookupByEmail':
            email = parameters.get('email')
            if not email:
                response_body = {'error': 'email is required'}
            else:
                customer = get_customer_by_email(email)
                if customer:
                    response_body = {
                        'success': True,
                        'customer_id': customer.get('customer_id'),
                        'name': customer.get('name'),
                        'email': customer.get('email'),
                        'account_type': customer.get('account_type')
                    }
                else:
                    response_body = {
                        'success': False,
                        'error': f'No customer found with email {email}'
                    }
        else:
            response_body = {'error': f'Unknown API path: {api_path}'}

    except Exception as e:
        logger.error(f"Error processing request: {str(e)}")
        response_body = {'error': str(e)}

    # Format response for Bedrock Agent
    action_response = {
        'actionGroup': action_group,
        'apiPath': api_path,
        'httpMethod': http_method,
        'httpStatusCode': 200,
        'responseBody': {
            'application/json': {
                'body': json.dumps(response_body, cls=DecimalEncoder)
            }
        }
    }

    api_response = {
        'messageVersion': '1.0',
        'response': action_response
    }

    logger.info(f"Returning response: {json.dumps(api_response)}")
    return api_response
