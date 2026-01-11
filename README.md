# AWS Bedrock Enterprise Chatbot

A production-ready enterprise chatbot using AWS Bedrock with Knowledge Bases, Agents, and multimodal RAG capabilities.

## Features

- **Knowledge Base with RAG**: Query company documents (FAQs, policies, product docs) using vector embeddings
- **Multimodal Support**: Process both text and images using Titan multimodal embeddings
- **Database Integration**: Query customer data from Aurora PostgreSQL and DynamoDB
- **Agent Orchestration**: Bedrock Agent coordinates between knowledge base and action groups
- **Enterprise Security**: VPC deployment, encryption, IAM roles with least privilege

## Architecture

```
User → Bedrock Agent → Knowledge Base (S3 + Embeddings)
                    ↓
               Lambda Functions → Aurora PostgreSQL / DynamoDB
                    ↓
               Response to User
```

## Quick Start

### Prerequisites

- AWS Account with Bedrock model access enabled
- Terraform v1.5+
- Python 3.9+
- AWS credentials configured

### Deployment

1. **Deploy Infrastructure**
   ```bash
   cd terraform
   terraform init
   terraform apply
   ```

2. **Upload Documents**
   ```bash
   aws s3 cp sample_data/faqs/ s3://YOUR-BUCKET/faqs/ --recursive
   ```

3. **Configure Bedrock (Console)**
   - Create Knowledge Base
   - Create Agent with action groups
   - See [TUTORIAL.md](TUTORIAL.md) for detailed steps

4. **Seed Sample Data**
   ```bash
   cd sample_data
   python seed_data.py
   ```

5. **Test the Chatbot**
   - Use the Bedrock console test panel
   - Try queries like "What's my balance?" or "What are your pricing plans?"

## Project Structure

```
├── terraform/                 # Infrastructure as Code
│   ├── providers.tf          # AWS provider configuration
│   ├── variables.tf          # Input variables
│   ├── vpc.tf                # VPC, subnets, security groups
│   ├── aurora.tf             # Aurora PostgreSQL cluster
│   ├── dynamodb.tf           # DynamoDB tables
│   ├── s3.tf                 # S3 buckets for knowledge base
│   ├── iam.tf                # IAM roles and policies
│   ├── lambda.tf             # Lambda function configuration
│   └── outputs.tf            # Output values
│
├── lambda/                    # Lambda function code
│   ├── account_lookup/       # Account balance & transactions
│   └── customer_service/     # Support tickets & service requests
│
├── sample_data/              # Sample data for testing
│   ├── faqs/                 # FAQ documents
│   └── seed_data.py          # DynamoDB data seeder
│
├── docs/                     # Documentation & schemas
│   ├── openapi-account-lookup.yaml
│   └── openapi-customer-service.yaml
│
├── TUTORIAL.md               # Detailed step-by-step tutorial
└── README.md                 # This file
```

## Documentation

- [Full Tutorial](TUTORIAL.md) - Step-by-step guide with console screenshots
- [OpenAPI Schemas](docs/) - API definitions for action groups

## Configuration

Copy the example variables file:
```bash
cp terraform/terraform.tfvars.example terraform/terraform.tfvars
```

Key variables:
- `aws_region` - AWS region (default: us-east-1)
- `project_name` - Resource name prefix
- `aurora_instance_class` - Database instance size

## Costs

Estimated costs (us-east-1, minimal usage):
- Aurora PostgreSQL: ~$50-100/month
- DynamoDB (on-demand): Pay per request
- Lambda: Pay per invocation
- Bedrock: Pay per token
- OpenSearch Serverless: ~$20-50/month
- NAT Gateway: ~$30-50/month

**Tip**: Use `terraform destroy` when not in use to avoid charges.

## Security

- VPC with private subnets for databases
- VPC endpoints for S3 and DynamoDB
- Secrets Manager for database credentials
- Encryption at rest for all data stores
- IAM roles with least-privilege policies

## Contributing

1. Fork the repository
2. Create a feature branch
3. Submit a pull request

## License

MIT License - See LICENSE file for details.
