# =============================================================================
# AWS Bedrock Enterprise Chatbot - Aurora PostgreSQL Configuration
# =============================================================================

# Random password for Aurora master user
resource "random_password" "aurora_master" {
  length           = 32
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

# Store Aurora credentials in Secrets Manager
resource "aws_secretsmanager_secret" "aurora_credentials" {
  name                    = "${var.project_name}-aurora-credentials"
  description             = "Aurora PostgreSQL master credentials"
  recovery_window_in_days = 7

  tags = {
    Name = "${var.project_name}-aurora-credentials"
  }
}

resource "aws_secretsmanager_secret_version" "aurora_credentials" {
  secret_id = aws_secretsmanager_secret.aurora_credentials.id
  secret_string = jsonencode({
    username = var.aurora_master_username
    password = random_password.aurora_master.result
    engine   = "postgres"
    host     = aws_rds_cluster.main.endpoint
    port     = 5432
    dbname   = var.aurora_database_name
  })
}

# Aurora Subnet Group
resource "aws_db_subnet_group" "aurora" {
  name        = "${var.project_name}-aurora-subnet-group"
  description = "Aurora PostgreSQL subnet group"
  subnet_ids  = aws_subnet.private[*].id

  tags = {
    Name = "${var.project_name}-aurora-subnet-group"
  }
}

# Aurora Parameter Group
resource "aws_rds_cluster_parameter_group" "aurora" {
  name        = "${var.project_name}-aurora-pg"
  family      = "aurora-postgresql15"
  description = "Aurora PostgreSQL parameter group"

  parameter {
    name  = "log_statement"
    value = "all"
  }

  parameter {
    name  = "log_min_duration_statement"
    value = "1000"
  }

  tags = {
    Name = "${var.project_name}-aurora-pg"
  }
}

# Aurora Cluster
resource "aws_rds_cluster" "main" {
  cluster_identifier     = "${var.project_name}-aurora-cluster"
  engine                 = "aurora-postgresql"
  engine_version         = "15.4"
  database_name          = var.aurora_database_name
  master_username        = var.aurora_master_username
  master_password        = random_password.aurora_master.result

  db_subnet_group_name            = aws_db_subnet_group.aurora.name
  vpc_security_group_ids          = [aws_security_group.aurora.id]
  db_cluster_parameter_group_name = aws_rds_cluster_parameter_group.aurora.name

  storage_encrypted   = true
  deletion_protection = false  # Set to true in production
  skip_final_snapshot = true   # Set to false in production

  backup_retention_period = 7
  preferred_backup_window = "03:00-04:00"

  enabled_cloudwatch_logs_exports = ["postgresql"]

  tags = {
    Name = "${var.project_name}-aurora-cluster"
  }
}

# Aurora Cluster Instance
resource "aws_rds_cluster_instance" "main" {
  count                = 1  # Increase for production
  identifier           = "${var.project_name}-aurora-instance-${count.index + 1}"
  cluster_identifier   = aws_rds_cluster.main.id
  instance_class       = var.aurora_instance_class
  engine               = aws_rds_cluster.main.engine
  engine_version       = aws_rds_cluster.main.engine_version
  db_subnet_group_name = aws_db_subnet_group.aurora.name

  publicly_accessible     = false
  performance_insights_enabled = true

  tags = {
    Name = "${var.project_name}-aurora-instance-${count.index + 1}"
  }
}

# Output Aurora connection details
output "aurora_cluster_endpoint" {
  description = "Aurora cluster endpoint"
  value       = aws_rds_cluster.main.endpoint
}

output "aurora_cluster_reader_endpoint" {
  description = "Aurora cluster reader endpoint"
  value       = aws_rds_cluster.main.reader_endpoint
}

output "aurora_secret_arn" {
  description = "Aurora credentials secret ARN"
  value       = aws_secretsmanager_secret.aurora_credentials.arn
}
