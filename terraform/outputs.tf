# =============================================================================
# AWS Bedrock Enterprise Chatbot - Main Outputs
# =============================================================================

output "summary" {
  description = "Summary of deployed resources for Bedrock console configuration"
  value = <<-EOT

    ============================================================
    AWS Bedrock Enterprise Chatbot - Deployment Summary
    ============================================================

    REGION: ${var.aws_region}
    ACCOUNT ID: ${data.aws_caller_identity.current.account_id}

    ------------------------------------------------------------
    S3 BUCKETS (for Knowledge Base)
    ------------------------------------------------------------
    Knowledge Base Bucket: ${aws_s3_bucket.knowledge_base.bucket}
    Knowledge Base ARN: ${aws_s3_bucket.knowledge_base.arn}

    Upload your documents to:
    - s3://${aws_s3_bucket.knowledge_base.bucket}/faqs/
    - s3://${aws_s3_bucket.knowledge_base.bucket}/policies/
    - s3://${aws_s3_bucket.knowledge_base.bucket}/product-docs/
    - s3://${aws_s3_bucket.knowledge_base.bucket}/images/

    ------------------------------------------------------------
    IAM ROLES (for Bedrock Console)
    ------------------------------------------------------------
    Bedrock Agent Role ARN: ${aws_iam_role.bedrock_agent.arn}
    Knowledge Base Role ARN: ${aws_iam_role.bedrock_kb.arn}
    Lambda Execution Role ARN: ${aws_iam_role.lambda_execution.arn}

    ------------------------------------------------------------
    LAMBDA FUNCTIONS (for Agent Action Groups)
    ------------------------------------------------------------
    Account Lookup: ${aws_lambda_function.account_lookup.arn}
    Customer Service: ${aws_lambda_function.customer_service.arn}

    ------------------------------------------------------------
    DATABASES
    ------------------------------------------------------------
    Aurora Cluster Endpoint: ${aws_rds_cluster.main.endpoint}
    Aurora Secret ARN: ${aws_secretsmanager_secret.aurora_credentials.arn}

    DynamoDB Tables:
    - Customer Accounts: ${aws_dynamodb_table.customer_accounts.name}
    - Transactions: ${aws_dynamodb_table.transactions.name}
    - Chat Sessions: ${aws_dynamodb_table.chat_sessions.name}

    ------------------------------------------------------------
    VPC CONFIGURATION
    ------------------------------------------------------------
    VPC ID: ${aws_vpc.main.id}
    Private Subnets: ${join(", ", aws_subnet.private[*].id)}

    ============================================================
    NEXT STEPS:
    1. Upload sample documents to S3 knowledge base bucket
    2. Configure Knowledge Base in Bedrock Console
    3. Create Bedrock Agent in Console
    4. Add Action Groups pointing to Lambda functions
    5. Test the chatbot!
    ============================================================

  EOT
}
