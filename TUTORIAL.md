# Enterprise LLM Chatbot with AWS Bedrock - Complete Tutorial

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Part 1: Deploy Infrastructure with Terraform](#part-1-deploy-infrastructure-with-terraform)
5. [Part 2: Upload Knowledge Base Documents](#part-2-upload-knowledge-base-documents)
6. [Part 3: Create Bedrock Knowledge Base (Console)](#part-3-create-bedrock-knowledge-base-console)
7. [Part 4: Create Bedrock Agent (Console)](#part-4-create-bedrock-agent-console)
8. [Part 5: Add Action Groups](#part-5-add-action-groups)
9. [Part 6: Test the Chatbot](#part-6-test-the-chatbot)
10. [Part 7: Seed Sample Data](#part-7-seed-sample-data)
11. [Cleanup](#cleanup)
12. [Troubleshooting](#troubleshooting)

---

## Overview

This tutorial guides you through building a production-ready enterprise chatbot using AWS Bedrock that can:

- **Answer questions** from company FAQs using a Knowledge Base with multimodal embeddings
- **Query databases** (Aurora PostgreSQL/DynamoDB) to fetch real-time data like account balances
- **Process service requests** through Bedrock Agents orchestrating Lambda functions
- **Scale securely** in an enterprise environment

### What You'll Build

By the end of this tutorial, you'll have:

1. A VPC with public/private subnets for secure networking
2. Aurora PostgreSQL and DynamoDB databases for customer data
3. S3 bucket with embedded company documents (FAQs, policies)
4. Lambda functions for database queries and service operations
5. A Bedrock Knowledge Base with vector embeddings
6. A Bedrock Agent that orchestrates everything

### Time Required

- Infrastructure deployment: ~20 minutes
- Bedrock console configuration: ~30 minutes
- Testing and validation: ~15 minutes

---

## Architecture

```
                                    ┌─────────────────────────────────────────┐
                                    │           AWS Bedrock                    │
                                    │  ┌─────────────────────────────────────┐ │
                                    │  │         Bedrock Agent               │ │
                                    │  │   (Claude 3 Sonnet/Haiku)           │ │
                                    │  └──────────┬───────────┬──────────────┘ │
                                    │             │           │                │
                                    │  ┌──────────▼───┐  ┌────▼─────────────┐  │
                                    │  │ Knowledge    │  │  Action Groups   │  │
                                    │  │ Base         │  │                  │  │
                                    │  │ (RAG)        │  │ - Account Lookup │  │
                                    │  └──────────────┘  │ - Customer Svc   │  │
                                    │                    └────────┬─────────┘  │
                                    └─────────────────────────────┼────────────┘
                                                                  │
                    ┌─────────────────────────────────────────────┼─────────────┐
                    │                     VPC                     │             │
                    │  ┌───────────────┐              ┌───────────▼──────────┐  │
                    │  │     S3        │              │    Lambda Functions  │  │
                    │  │  (Documents)  │              │                      │  │
                    │  │  - FAQs       │              │  - account_lookup    │  │
                    │  │  - Policies   │              │  - customer_service  │  │
                    │  │  - Images     │              └───────────┬──────────┘  │
                    │  └───────────────┘                          │             │
                    │                                             │             │
                    │  ┌──────────────────────────────────────────┴──────────┐  │
                    │  │                   Private Subnets                    │  │
                    │  │  ┌────────────────────┐  ┌────────────────────────┐  │  │
                    │  │  │  Aurora PostgreSQL │  │       DynamoDB         │  │  │
                    │  │  │  (Customer Data)   │  │  - Customer Accounts   │  │  │
                    │  │  │                    │  │  - Transactions        │  │  │
                    │  │  └────────────────────┘  └────────────────────────┘  │  │
                    │  └──────────────────────────────────────────────────────┘  │
                    └────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

### Required

- AWS Account with administrator access
- Terraform v1.5+ installed locally
- Python 3.9+ (for seeding sample data)
- AWS credentials configured (`~/.aws/credentials` or environment variables)

### Bedrock Model Access

Before starting, you need to enable access to the required foundation models in Bedrock:

1. Open the [AWS Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. In the left navigation, click **Model access**
3. Click **Manage model access**
4. Enable the following models:
   - **Anthropic Claude 3 Sonnet** (for the agent)
   - **Anthropic Claude 3 Haiku** (optional, for faster responses)
   - **Amazon Titan Text Embeddings V2** (for knowledge base)
   - **Amazon Titan Multimodal Embeddings G1** (for image embeddings)
5. Click **Save changes**

> **Note**: Model access approval may take a few minutes.

---

## Part 1: Deploy Infrastructure with Terraform

### Step 1.1: Initialize Terraform

Navigate to the terraform directory and initialize:

```bash
cd terraform
terraform init
```

### Step 1.2: Review the Configuration

Review the variables in `variables.tf` and customize if needed:

```hcl
# Example customizations in terraform.tfvars
aws_region         = "us-east-1"
project_name       = "bedrock-enterprise-chatbot"
environment        = "dev"
aurora_instance_class = "db.r6g.large"
```

### Step 1.3: Plan the Deployment

```bash
terraform plan -out=tfplan
```

Review the planned resources:
- VPC with public/private subnets
- NAT Gateways for private subnet internet access
- Aurora PostgreSQL cluster
- DynamoDB tables
- S3 buckets for knowledge base and Lambda packages
- Lambda functions
- IAM roles for Bedrock, Lambda, and Knowledge Base

### Step 1.4: Apply the Configuration

```bash
terraform apply tfplan
```

This will take approximately 15-20 minutes (Aurora cluster creation takes time).

### Step 1.5: Note the Outputs

After successful deployment, note the important outputs:

```
Outputs:

knowledge_base_bucket_name = "bedrock-enterprise-chatbot-knowledge-base-123456789012"
bedrock_agent_role_arn = "arn:aws:iam::123456789012:role/bedrock-enterprise-chatbot-bedrock-agent-role"
bedrock_kb_role_arn = "arn:aws:iam::123456789012:role/bedrock-enterprise-chatbot-bedrock-kb-role"
account_lookup_lambda_arn = "arn:aws:lambda:us-east-1:123456789012:function:bedrock-enterprise-chatbot-account-lookup"
customer_service_lambda_arn = "arn:aws:lambda:us-east-1:123456789012:function:bedrock-enterprise-chatbot-customer-service"
```

Save these values - you'll need them for the Bedrock console configuration.

---

## Part 2: Upload Knowledge Base Documents

### Step 2.1: Upload FAQs and Documents

Upload the sample documents to S3. You can do this via the AWS Console or using the AWS CLI:

**Option A: AWS Console**

1. Open the [S3 Console](https://console.aws.amazon.com/s3/)
2. Navigate to your knowledge base bucket
3. Upload files to the appropriate folders:
   - `faqs/` - FAQ documents
   - `policies/` - Company policies
   - `product-docs/` - Product documentation
   - `images/` - Product images (for multimodal embeddings)

**Option B: Using provided sample data**

```bash
# From the project root directory
aws s3 cp sample_data/faqs/ s3://YOUR-BUCKET-NAME/faqs/ --recursive
```

### Step 2.2: Verify Upload

Confirm files are uploaded:

1. Open S3 Console
2. Navigate to your bucket
3. Verify files exist in the `faqs/` folder

---

## Part 3: Create Bedrock Knowledge Base (Console)

### Step 3.1: Navigate to Bedrock Console

1. Open the [AWS Bedrock Console](https://console.aws.amazon.com/bedrock/)
2. Ensure you're in the correct region (same as Terraform deployment)
3. In the left navigation, under **Orchestration**, click **Knowledge bases**

### Step 3.2: Create Knowledge Base

1. Click **Create knowledge base**

2. **Step 1: Provide knowledge base details**
   - **Name**: `enterprise-chatbot-kb`
   - **Description**: `Knowledge base for enterprise chatbot containing FAQs, policies, and product documentation`
   - **IAM role**: Select **Choose an existing service role**
   - **Service role ARN**: Paste the `bedrock_kb_role_arn` from Terraform outputs
   - Click **Next**

3. **Step 2: Set up data source**
   - **Data source name**: `company-documents`
   - **S3 URI**: Click **Browse S3** and select your knowledge base bucket
   - Under **Advanced settings**:
     - **Chunking strategy**: Select **Fixed size chunking**
     - **Maximum tokens**: `512`
     - **Overlap percentage**: `20`
   - Click **Next**

4. **Step 3: Select embeddings model and configure vector store**
   - **Embeddings model**: Select **Titan Text Embeddings v2**
   - **Vector database**: Select **Quick create a new vector store**
     - This automatically creates an OpenSearch Serverless collection
   - Click **Next**

5. **Step 4: Review and create**
   - Review all settings
   - Click **Create knowledge base**

### Step 3.3: Sync the Data Source

After creation:

1. Click on your newly created knowledge base
2. In the **Data sources** section, select your data source
3. Click **Sync**
4. Wait for the sync to complete (status changes to "Available")

> **Note**: Initial sync may take 5-10 minutes depending on document volume.

### Step 3.4: Test the Knowledge Base

1. In your knowledge base details page, scroll to **Test knowledge base**
2. Enter a test query: `What are your pricing plans?`
3. Click **Run**
4. Verify you receive relevant responses from your uploaded documents

---

## Part 4: Create Bedrock Agent (Console)

### Step 4.1: Navigate to Agents

1. In the Bedrock Console left navigation, click **Agents**
2. Click **Create agent**

### Step 4.2: Configure Agent Details

**Step 1: Provide agent details**

- **Agent name**: `enterprise-customer-assistant`
- **Agent description**:
  ```
  An enterprise customer service assistant that can answer questions about
  company policies, products, and FAQs. It can also look up customer account
  information, check balances, view transaction history, and process service requests.
  ```
- **User input**: Select **Enabled** (allows free-form user input)
- Click **Next**

### Step 4.3: Select Model

**Step 2: Select model**

- **Model**: Select **Anthropic Claude 3 Sonnet**
- **Instructions for the Agent**:

```
You are an enterprise customer service assistant for Acme Enterprise Solutions. Your role is to help customers with:

1. GENERAL INQUIRIES: Answer questions about our products, services, pricing, and policies using the knowledge base.

2. ACCOUNT LOOKUPS: When customers ask about their account balance, transactions, or account summary:
   - Ask for their customer ID if not provided
   - Use the Account Lookup action group to retrieve their information
   - Present the information clearly and professionally

3. CUSTOMER SERVICE: Help customers with:
   - Creating support tickets for issues
   - Updating their profile information
   - Submitting service requests (upgrades, downgrades, billing inquiries)
   - Checking ticket status

GUIDELINES:
- Always be professional, helpful, and empathetic
- If you don't know something, use the knowledge base first
- For account-specific information, always use the action groups
- Never make up account information - only report what the systems return
- If an operation fails, apologize and offer to create a support ticket
- Confirm customer identity (customer ID) before sharing sensitive account information
- Provide clear explanations of any charges or transactions
```

- Click **Next**

### Step 4.4: Add Action Groups (Skip for now)

- We'll add action groups after initial agent creation
- Click **Next**

### Step 4.5: Add Knowledge Base

**Step 4: Select knowledge bases**

1. Click **Add**
2. Select your previously created knowledge base (`enterprise-chatbot-kb`)
3. **Knowledge base instructions**:
```
Use this knowledge base to answer questions about:
- Company policies and procedures
- Product features and pricing
- Frequently asked questions
- Technical documentation
Only use information from this knowledge base for general inquiries. For account-specific data, use the action groups.
```
4. Click **Add**
5. Click **Next**

### Step 4.6: Review and Create

1. Review all settings
2. Click **Create agent**

---

## Part 5: Add Action Groups

### Step 5.1: Add Account Lookup Action Group

1. In your agent's detail page, scroll to **Action groups**
2. Click **Add**

**Configure Action Group:**

- **Name**: `AccountLookup`
- **Description**: `Retrieves customer account information including balances, transactions, and account summaries`
- **Action group type**: Select **Define with API schemas**

**API Schema:**

1. Select **Define with in-line OpenAPI schema editor**
2. Copy the contents of `docs/openapi-account-lookup.yaml` and paste into the editor

**Action group invocation:**

1. Select **Select an existing Lambda function**
2. **Lambda function**: Select `bedrock-enterprise-chatbot-account-lookup`
3. **Lambda function version**: Select `$LATEST`

4. Click **Add**

### Step 5.2: Add Customer Service Action Group

1. Click **Add** again in the Action groups section

**Configure Action Group:**

- **Name**: `CustomerService`
- **Description**: `Handles customer service operations including support tickets, profile updates, and service requests`
- **Action group type**: Select **Define with API schemas**

**API Schema:**

1. Select **Define with in-line OpenAPI schema editor**
2. Copy the contents of `docs/openapi-customer-service.yaml` and paste into the editor

**Action group invocation:**

1. Select **Select an existing Lambda function**
2. **Lambda function**: Select `bedrock-enterprise-chatbot-customer-service`
3. **Lambda function version**: Select `$LATEST`

4. Click **Add**

### Step 5.3: Save and Prepare Agent

1. Click **Save** to save the agent configuration
2. Click **Prepare** to prepare the agent for testing
3. Wait for the status to change to "Prepared"

---

## Part 6: Test the Chatbot

### Step 6.1: Test in Console

In the agent's detail page, use the **Test** panel on the right side.

**Test Queries:**

1. **Knowledge Base Query:**
   ```
   What pricing plans do you offer?
   ```
   Expected: Response from knowledge base about Starter, Professional, and Enterprise plans

2. **Account Balance Query:**
   ```
   What is the balance for customer CUST-001?
   ```
   Expected: Agent invokes Lambda, returns balance information

3. **Transaction History:**
   ```
   Show me the recent transactions for customer CUST-002
   ```
   Expected: List of recent transactions

4. **Create Support Ticket:**
   ```
   I need to create a support ticket for customer CUST-001. The issue is that they're having trouble logging in.
   ```
   Expected: Ticket created with confirmation

5. **Mixed Query:**
   ```
   I'm customer CUST-003. What's my account balance, and also can you tell me about your refund policy?
   ```
   Expected: Balance from Lambda + refund policy from knowledge base

### Step 6.2: Review Trace

For each query, expand the **Trace** section to see:
- Which knowledge bases were queried
- Which action groups were invoked
- The full reasoning process

---

## Part 7: Seed Sample Data

### Step 7.1: Install Dependencies

```bash
cd sample_data
pip install boto3
```

### Step 7.2: Run Seeder

```bash
python seed_data.py --region us-east-1 --project bedrock-enterprise-chatbot
```

This populates DynamoDB with:
- 5 sample customer accounts
- 50-100 sample transactions

### Step 7.3: Verify Data

1. Open [DynamoDB Console](https://console.aws.amazon.com/dynamodb/)
2. Click on **Tables**
3. Select `bedrock-enterprise-chatbot-customer-accounts`
4. Click **Explore table items**
5. Verify customer records exist

---

## Cleanup

To avoid ongoing charges, clean up resources when done:

### Step 1: Delete Bedrock Agent

1. Open Bedrock Console → Agents
2. Select your agent
3. Click **Delete**
4. Confirm deletion

### Step 2: Delete Knowledge Base

1. Open Bedrock Console → Knowledge bases
2. Select your knowledge base
3. Click **Delete**
4. Confirm deletion (this also deletes the OpenSearch collection)

### Step 3: Destroy Terraform Resources

```bash
cd terraform
terraform destroy
```

Type `yes` to confirm. This removes:
- VPC and all networking components
- Aurora cluster
- DynamoDB tables
- S3 buckets
- Lambda functions
- IAM roles

---

## Troubleshooting

### Common Issues

**Issue: Lambda function not found in action group dropdown**

- Verify Lambda functions were created by Terraform
- Check that Lambda permission allows Bedrock to invoke it
- Ensure you're in the same region

**Issue: Knowledge base sync fails**

- Verify S3 bucket policy allows Bedrock access
- Check IAM role has necessary permissions
- Ensure documents are in supported formats (PDF, TXT, MD, HTML)

**Issue: Agent returns "I don't have access to that information"**

- Verify action group is properly configured
- Check Lambda function logs in CloudWatch
- Ensure Lambda has permissions to access DynamoDB

**Issue: Balance lookup returns "customer not found"**

- Run the seed script to populate sample data
- Verify customer ID format (e.g., CUST-001)

### Viewing Logs

**Lambda Logs:**
1. Open [CloudWatch Console](https://console.aws.amazon.com/cloudwatch/)
2. Navigate to **Log groups**
3. Select `/aws/lambda/bedrock-enterprise-chatbot-account-lookup`
4. Review recent log streams

**Bedrock Traces:**
- Enable **Model invocation logging** in Bedrock settings
- View traces in CloudWatch Logs

---

## Next Steps

### Enhancements

1. **Add Guardrails**: Configure Bedrock Guardrails to filter harmful content
2. **Enable Streaming**: Implement streaming responses for better UX
3. **Add Authentication**: Integrate with Amazon Cognito for user authentication
4. **Multi-turn Conversations**: Enable session memory for context retention
5. **Multimodal Support**: Add image analysis capabilities

### Production Considerations

1. **High Availability**: Deploy Aurora with multiple read replicas
2. **Monitoring**: Set up CloudWatch alarms for Lambda errors and latency
3. **Cost Optimization**: Use provisioned concurrency for Lambda
4. **Security**: Implement VPC endpoints for all AWS services
5. **Compliance**: Enable encryption with customer-managed KMS keys

---

## Resources

- [AWS Bedrock Documentation](https://docs.aws.amazon.com/bedrock/)
- [Bedrock Agent Developer Guide](https://docs.aws.amazon.com/bedrock/latest/userguide/agents.html)
- [Knowledge Base Best Practices](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)
- [Terraform AWS Provider](https://registry.terraform.io/providers/hashicorp/aws/latest)

---

## License

This tutorial and associated code are provided for educational purposes. See LICENSE file for details.
