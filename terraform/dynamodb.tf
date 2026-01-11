# =============================================================================
# AWS Bedrock Enterprise Chatbot - DynamoDB Configuration
# =============================================================================

# DynamoDB Table for Customer Accounts
resource "aws_dynamodb_table" "customer_accounts" {
  name         = "${var.project_name}-customer-accounts"
  billing_mode = var.dynamodb_billing_mode
  hash_key     = "customer_id"

  attribute {
    name = "customer_id"
    type = "S"
  }

  attribute {
    name = "email"
    type = "S"
  }

  global_secondary_index {
    name            = "email-index"
    hash_key        = "email"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name = "${var.project_name}-customer-accounts"
  }
}

# DynamoDB Table for Transactions
resource "aws_dynamodb_table" "transactions" {
  name         = "${var.project_name}-transactions"
  billing_mode = var.dynamodb_billing_mode
  hash_key     = "customer_id"
  range_key    = "transaction_id"

  attribute {
    name = "customer_id"
    type = "S"
  }

  attribute {
    name = "transaction_id"
    type = "S"
  }

  attribute {
    name = "transaction_date"
    type = "S"
  }

  global_secondary_index {
    name            = "date-index"
    hash_key        = "customer_id"
    range_key       = "transaction_date"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  tags = {
    Name = "${var.project_name}-transactions"
  }
}

# DynamoDB Table for Chat Sessions (optional - for conversation history)
resource "aws_dynamodb_table" "chat_sessions" {
  name         = "${var.project_name}-chat-sessions"
  billing_mode = var.dynamodb_billing_mode
  hash_key     = "session_id"
  range_key    = "timestamp"

  attribute {
    name = "session_id"
    type = "S"
  }

  attribute {
    name = "timestamp"
    type = "N"
  }

  attribute {
    name = "customer_id"
    type = "S"
  }

  global_secondary_index {
    name            = "customer-index"
    hash_key        = "customer_id"
    range_key       = "timestamp"
    projection_type = "ALL"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  tags = {
    Name = "${var.project_name}-chat-sessions"
  }
}

# Outputs
output "dynamodb_customer_accounts_table" {
  description = "DynamoDB customer accounts table name"
  value       = aws_dynamodb_table.customer_accounts.name
}

output "dynamodb_transactions_table" {
  description = "DynamoDB transactions table name"
  value       = aws_dynamodb_table.transactions.name
}

output "dynamodb_chat_sessions_table" {
  description = "DynamoDB chat sessions table name"
  value       = aws_dynamodb_table.chat_sessions.name
}
