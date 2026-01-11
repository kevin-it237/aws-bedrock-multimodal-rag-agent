# =============================================================================
# AWS Bedrock Enterprise Chatbot - S3 Configuration
# =============================================================================

# S3 Bucket for Knowledge Base Documents
resource "aws_s3_bucket" "knowledge_base" {
  bucket = "${var.project_name}-knowledge-base-${data.aws_caller_identity.current.account_id}"

  tags = {
    Name = "${var.project_name}-knowledge-base"
  }
}

# Enable versioning for knowledge base bucket
resource "aws_s3_bucket_versioning" "knowledge_base" {
  bucket = aws_s3_bucket.knowledge_base.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Enable server-side encryption
resource "aws_s3_bucket_server_side_encryption_configuration" "knowledge_base" {
  bucket = aws_s3_bucket.knowledge_base.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = true
  }
}

# Block public access
resource "aws_s3_bucket_public_access_block" "knowledge_base" {
  bucket = aws_s3_bucket.knowledge_base.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Bucket policy for Bedrock access
resource "aws_s3_bucket_policy" "knowledge_base" {
  bucket = aws_s3_bucket.knowledge_base.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AllowBedrockAccess"
        Effect = "Allow"
        Principal = {
          Service = "bedrock.amazonaws.com"
        }
        Action = [
          "s3:GetObject",
          "s3:ListBucket"
        ]
        Resource = [
          aws_s3_bucket.knowledge_base.arn,
          "${aws_s3_bucket.knowledge_base.arn}/*"
        ]
        Condition = {
          StringEquals = {
            "aws:SourceAccount" = data.aws_caller_identity.current.account_id
          }
        }
      }
    ]
  })
}

# Create folder structure in S3
resource "aws_s3_object" "faqs_folder" {
  bucket  = aws_s3_bucket.knowledge_base.id
  key     = "faqs/"
  content = ""
}

resource "aws_s3_object" "policies_folder" {
  bucket  = aws_s3_bucket.knowledge_base.id
  key     = "policies/"
  content = ""
}

resource "aws_s3_object" "product_docs_folder" {
  bucket  = aws_s3_bucket.knowledge_base.id
  key     = "product-docs/"
  content = ""
}

resource "aws_s3_object" "images_folder" {
  bucket  = aws_s3_bucket.knowledge_base.id
  key     = "images/"
  content = ""
}

# S3 Bucket for Lambda deployment packages
resource "aws_s3_bucket" "lambda_packages" {
  bucket = "${var.project_name}-lambda-packages-${data.aws_caller_identity.current.account_id}"

  tags = {
    Name = "${var.project_name}-lambda-packages"
  }
}

resource "aws_s3_bucket_versioning" "lambda_packages" {
  bucket = aws_s3_bucket.lambda_packages.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lambda_packages" {
  bucket = aws_s3_bucket.lambda_packages.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_public_access_block" "lambda_packages" {
  bucket = aws_s3_bucket.lambda_packages.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# Outputs
output "knowledge_base_bucket_name" {
  description = "S3 bucket name for knowledge base"
  value       = aws_s3_bucket.knowledge_base.bucket
}

output "knowledge_base_bucket_arn" {
  description = "S3 bucket ARN for knowledge base"
  value       = aws_s3_bucket.knowledge_base.arn
}

output "lambda_packages_bucket_name" {
  description = "S3 bucket name for Lambda packages"
  value       = aws_s3_bucket.lambda_packages.bucket
}
