"""
Customer Service Lambda Function for Bedrock Agent

This Lambda function handles customer service operations including:
- Creating support tickets
- Updating customer information
- Processing service requests
- Querying Aurora PostgreSQL for detailed records
"""

import json
import os
import logging
from datetime import datetime
from decimal import Decimal
import boto3

# Configure logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize AWS clients
dynamodb = boto3.resource('dynamodb')
secrets_client = boto3.client('secretsmanager')

# Get configuration from environment variables
CUSTOMER_ACCOUNTS_TABLE = os.environ.get('CUSTOMER_ACCOUNTS_TABLE')
CHAT_SESSIONS_TABLE = os.environ.get('CHAT_SESSIONS_TABLE')
AURORA_SECRET_ARN = os.environ.get('AURORA_SECRET_ARN')
AURORA_CLUSTER_ENDPOINT = os.environ.get('AURORA_CLUSTER_ENDPOINT')

# Database connection (lazy initialization)
_db_connection = None


class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder for Decimal types."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def get_db_credentials():
    """Retrieve database credentials from Secrets Manager."""
    try:
        response = secrets_client.get_secret_value(SecretId=AURORA_SECRET_ARN)
        return json.loads(response['SecretString'])
    except Exception as e:
        logger.error(f"Error retrieving DB credentials: {str(e)}")
        raise


def get_db_connection():
    """Get or create database connection."""
    global _db_connection

    if _db_connection is None:
        try:
            import psycopg2
            creds = get_db_credentials()
            _db_connection = psycopg2.connect(
                host=creds['host'],
                port=creds['port'],
                database=creds['dbname'],
                user=creds['username'],
                password=creds['password'],
                connect_timeout=10
            )
        except ImportError:
            logger.warning("psycopg2 not available, using mock connection")
            return None
        except Exception as e:
            logger.error(f"Error connecting to database: {str(e)}")
            return None

    return _db_connection


def create_support_ticket(customer_id: str, subject: str, description: str, priority: str = 'medium') -> dict:
    """Create a new support ticket for a customer."""
    ticket_id = f"TKT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{customer_id[:4]}"

    # Store in DynamoDB for quick access
    table = dynamodb.Table(CHAT_SESSIONS_TABLE)

    ticket_data = {
        'session_id': ticket_id,
        'timestamp': int(datetime.utcnow().timestamp()),
        'customer_id': customer_id,
        'type': 'support_ticket',
        'subject': subject,
        'description': description,
        'priority': priority,
        'status': 'open',
        'created_at': datetime.utcnow().isoformat(),
        'ttl': int((datetime.utcnow().timestamp()) + (90 * 24 * 60 * 60))  # 90 days TTL
    }

    try:
        table.put_item(Item=ticket_data)

        return {
            'success': True,
            'ticket_id': ticket_id,
            'message': f'Support ticket {ticket_id} created successfully',
            'status': 'open',
            'priority': priority,
            'estimated_response': '24 hours' if priority == 'high' else '48-72 hours'
        }
    except Exception as e:
        logger.error(f"Error creating support ticket: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def get_ticket_status(ticket_id: str) -> dict:
    """Get the status of an existing support ticket."""
    table = dynamodb.Table(CHAT_SESSIONS_TABLE)

    try:
        response = table.get_item(
            Key={
                'session_id': ticket_id,
                'timestamp': 0  # We need to query differently
            }
        )

        # Query by session_id pattern
        response = table.query(
            KeyConditionExpression=boto3.dynamodb.conditions.Key('session_id').eq(ticket_id)
        )

        items = response.get('Items', [])
        if not items:
            return {
                'success': False,
                'error': f'Ticket {ticket_id} not found'
            }

        ticket = items[0]
        return {
            'success': True,
            'ticket_id': ticket_id,
            'subject': ticket.get('subject'),
            'status': ticket.get('status'),
            'priority': ticket.get('priority'),
            'created_at': ticket.get('created_at'),
            'last_updated': ticket.get('updated_at', ticket.get('created_at'))
        }
    except Exception as e:
        logger.error(f"Error fetching ticket status: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def update_customer_info(customer_id: str, updates: dict) -> dict:
    """Update customer information in the database."""
    table = dynamodb.Table(CUSTOMER_ACCOUNTS_TABLE)

    # Allowed fields to update
    allowed_fields = ['name', 'email', 'phone', 'address', 'preferences']
    update_expression_parts = []
    expression_values = {}
    expression_names = {}

    for field, value in updates.items():
        if field in allowed_fields:
            update_expression_parts.append(f"#{field} = :{field}")
            expression_values[f":{field}"] = value
            expression_names[f"#{field}"] = field

    if not update_expression_parts:
        return {
            'success': False,
            'error': 'No valid fields to update'
        }

    # Add last_updated timestamp
    update_expression_parts.append("#updated = :updated")
    expression_values[":updated"] = datetime.utcnow().isoformat()
    expression_names["#updated"] = "last_updated"

    try:
        table.update_item(
            Key={'customer_id': customer_id},
            UpdateExpression="SET " + ", ".join(update_expression_parts),
            ExpressionAttributeValues=expression_values,
            ExpressionAttributeNames=expression_names,
            ConditionExpression="attribute_exists(customer_id)"
        )

        return {
            'success': True,
            'customer_id': customer_id,
            'message': 'Customer information updated successfully',
            'updated_fields': list(updates.keys())
        }
    except dynamodb.meta.client.exceptions.ConditionalCheckFailedException:
        return {
            'success': False,
            'error': f'Customer {customer_id} not found'
        }
    except Exception as e:
        logger.error(f"Error updating customer info: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def get_product_info(product_id: str) -> dict:
    """Get detailed product information from Aurora PostgreSQL."""
    conn = get_db_connection()

    if conn is None:
        # Return mock data if database not available
        return {
            'success': True,
            'product_id': product_id,
            'name': 'Enterprise Plan',
            'description': 'Full-featured enterprise solution with premium support',
            'price': 299.99,
            'currency': 'USD',
            'features': [
                'Unlimited API calls',
                '24/7 Premium Support',
                'Custom integrations',
                'Dedicated account manager'
            ],
            'availability': 'In Stock',
            'note': 'Mock data - database connection not configured'
        }

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, name, description, price, currency, features, availability
            FROM products
            WHERE id = %s
        """, (product_id,))

        row = cursor.fetchone()
        if row:
            return {
                'success': True,
                'product_id': row[0],
                'name': row[1],
                'description': row[2],
                'price': float(row[3]),
                'currency': row[4],
                'features': row[5],
                'availability': row[6]
            }
        else:
            return {
                'success': False,
                'error': f'Product {product_id} not found'
            }
    except Exception as e:
        logger.error(f"Error fetching product info: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def process_service_request(customer_id: str, request_type: str, details: str) -> dict:
    """Process a customer service request."""
    valid_request_types = [
        'account_upgrade',
        'account_downgrade',
        'feature_request',
        'billing_inquiry',
        'technical_support',
        'cancellation',
        'general_inquiry'
    ]

    if request_type not in valid_request_types:
        return {
            'success': False,
            'error': f'Invalid request type. Valid types: {", ".join(valid_request_types)}'
        }

    request_id = f"REQ-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    # Determine SLA based on request type
    sla_map = {
        'billing_inquiry': '4 hours',
        'technical_support': '2 hours',
        'cancellation': '24 hours',
        'account_upgrade': '1 hour',
        'account_downgrade': '24 hours',
        'feature_request': '1 week',
        'general_inquiry': '48 hours'
    }

    # Store in DynamoDB
    table = dynamodb.Table(CHAT_SESSIONS_TABLE)
    request_data = {
        'session_id': request_id,
        'timestamp': int(datetime.utcnow().timestamp()),
        'customer_id': customer_id,
        'type': 'service_request',
        'request_type': request_type,
        'details': details,
        'status': 'pending',
        'created_at': datetime.utcnow().isoformat(),
        'sla': sla_map.get(request_type, '48 hours'),
        'ttl': int((datetime.utcnow().timestamp()) + (30 * 24 * 60 * 60))  # 30 days TTL
    }

    try:
        table.put_item(Item=request_data)

        response_messages = {
            'account_upgrade': 'Your upgrade request has been submitted. Our team will process it shortly.',
            'account_downgrade': 'Your downgrade request has been logged. Please note changes will take effect at the end of your current billing cycle.',
            'billing_inquiry': 'Your billing inquiry has been received. Our billing team will respond within 4 hours.',
            'technical_support': 'Your technical support request has been escalated. A specialist will contact you within 2 hours.',
            'cancellation': 'We\'re sorry to see you go. Your cancellation request has been submitted for review.',
            'feature_request': 'Thank you for your feedback! Your feature request has been submitted to our product team.',
            'general_inquiry': 'Your inquiry has been received. We\'ll get back to you within 48 hours.'
        }

        return {
            'success': True,
            'request_id': request_id,
            'request_type': request_type,
            'status': 'pending',
            'expected_response': sla_map.get(request_type),
            'message': response_messages.get(request_type)
        }
    except Exception as e:
        logger.error(f"Error processing service request: {str(e)}")
        return {
            'success': False,
            'error': str(e)
        }


def lambda_handler(event, context):
    """
    Main Lambda handler for Bedrock Agent customer service action group.
    """
    logger.info(f"Received event: {json.dumps(event)}")

    # Extract action details
    action_group = event.get('actionGroup', '')
    api_path = event.get('apiPath', '')
    http_method = event.get('httpMethod', 'GET')
    parameters = {p['name']: p['value'] for p in event.get('parameters', [])}

    # Handle request body for POST requests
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
        # Route to appropriate handler
        if api_path == '/createTicket':
            customer_id = parameters.get('customer_id')
            subject = parameters.get('subject')
            description = parameters.get('description')
            priority = parameters.get('priority', 'medium')

            if not all([customer_id, subject, description]):
                response_body = {'error': 'customer_id, subject, and description are required'}
            else:
                response_body = create_support_ticket(customer_id, subject, description, priority)

        elif api_path == '/getTicketStatus':
            ticket_id = parameters.get('ticket_id')
            if not ticket_id:
                response_body = {'error': 'ticket_id is required'}
            else:
                response_body = get_ticket_status(ticket_id)

        elif api_path == '/updateCustomerInfo':
            customer_id = parameters.get('customer_id')
            if not customer_id:
                response_body = {'error': 'customer_id is required'}
            else:
                # Extract update fields
                updates = {}
                for field in ['name', 'email', 'phone', 'address']:
                    if field in parameters:
                        updates[field] = parameters[field]
                response_body = update_customer_info(customer_id, updates)

        elif api_path == '/getProductInfo':
            product_id = parameters.get('product_id')
            if not product_id:
                response_body = {'error': 'product_id is required'}
            else:
                response_body = get_product_info(product_id)

        elif api_path == '/submitServiceRequest':
            customer_id = parameters.get('customer_id')
            request_type = parameters.get('request_type')
            details = parameters.get('details', '')

            if not all([customer_id, request_type]):
                response_body = {'error': 'customer_id and request_type are required'}
            else:
                response_body = process_service_request(customer_id, request_type, details)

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
