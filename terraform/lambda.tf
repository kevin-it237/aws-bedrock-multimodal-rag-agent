# =============================================================================
# AWS Bedrock Enterprise Chatbot - Lambda Configuration
# =============================================================================

# -----------------------------------------------------------------------------
# Account Lookup Lambda Function
# -----------------------------------------------------------------------------

# Create deployment package for account lookup
data "archive_file" "account_lookup" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/account_lookup"
  output_path = "${path.module}/../lambda/account_lookup.zip"
}

resource "aws_lambda_function" "account_lookup" {
  filename         = data.archive_file.account_lookup.output_path
  function_name    = "${var.project_name}-account-lookup"
  role             = aws_iam_role.lambda_execution.arn
  handler          = "handler.lambda_handler"
  source_code_hash = data.archive_file.account_lookup.output_base64sha256
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size

  vpc_config {
    subnet_ids         = aws_subnet.private[*].id
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      CUSTOMER_ACCOUNTS_TABLE = aws_dynamodb_table.customer_accounts.name
      TRANSACTIONS_TABLE      = aws_dynamodb_table.transactions.name
      AURORA_SECRET_ARN       = aws_secretsmanager_secret.aurora_credentials.arn
      ENVIRONMENT             = var.environment
    }
  }

  tags = {
    Name = "${var.project_name}-account-lookup"
  }
}

# CloudWatch Log Group for account lookup
resource "aws_cloudwatch_log_group" "account_lookup" {
  name              = "/aws/lambda/${aws_lambda_function.account_lookup.function_name}"
  retention_in_days = 14

  tags = {
    Name = "${var.project_name}-account-lookup-logs"
  }
}

# Lambda permission for Bedrock to invoke
resource "aws_lambda_permission" "account_lookup_bedrock" {
  statement_id  = "AllowBedrockInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.account_lookup.function_name
  principal     = "bedrock.amazonaws.com"
  source_arn    = "arn:aws:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:agent/*"
}

# -----------------------------------------------------------------------------
# Customer Service Lambda Function
# -----------------------------------------------------------------------------

# Create deployment package for customer service
data "archive_file" "customer_service" {
  type        = "zip"
  source_dir  = "${path.module}/../lambda/customer_service"
  output_path = "${path.module}/../lambda/customer_service.zip"
}

resource "aws_lambda_function" "customer_service" {
  filename         = data.archive_file.customer_service.output_path
  function_name    = "${var.project_name}-customer-service"
  role             = aws_iam_role.lambda_execution.arn
  handler          = "handler.lambda_handler"
  source_code_hash = data.archive_file.customer_service.output_base64sha256
  runtime          = var.lambda_runtime
  timeout          = var.lambda_timeout
  memory_size      = var.lambda_memory_size

  vpc_config {
    subnet_ids         = aws_subnet.private[*].id
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      CUSTOMER_ACCOUNTS_TABLE = aws_dynamodb_table.customer_accounts.name
      CHAT_SESSIONS_TABLE     = aws_dynamodb_table.chat_sessions.name
      AURORA_SECRET_ARN       = aws_secretsmanager_secret.aurora_credentials.arn
      AURORA_CLUSTER_ENDPOINT = aws_rds_cluster.main.endpoint
      ENVIRONMENT             = var.environment
    }
  }

  tags = {
    Name = "${var.project_name}-customer-service"
  }
}

# CloudWatch Log Group for customer service
resource "aws_cloudwatch_log_group" "customer_service" {
  name              = "/aws/lambda/${aws_lambda_function.customer_service.function_name}"
  retention_in_days = 14

  tags = {
    Name = "${var.project_name}-customer-service-logs"
  }
}

# Lambda permission for Bedrock to invoke
resource "aws_lambda_permission" "customer_service_bedrock" {
  statement_id  = "AllowBedrockInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.customer_service.function_name
  principal     = "bedrock.amazonaws.com"
  source_arn    = "arn:aws:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:agent/*"
}

# -----------------------------------------------------------------------------
# Outputs
# -----------------------------------------------------------------------------

output "account_lookup_lambda_arn" {
  description = "Account lookup Lambda function ARN"
  value       = aws_lambda_function.account_lookup.arn
}

output "account_lookup_lambda_name" {
  description = "Account lookup Lambda function name"
  value       = aws_lambda_function.account_lookup.function_name
}

output "customer_service_lambda_arn" {
  description = "Customer service Lambda function ARN"
  value       = aws_lambda_function.customer_service.arn
}

output "customer_service_lambda_name" {
  description = "Customer service Lambda function name"
  value       = aws_lambda_function.customer_service.function_name
}
