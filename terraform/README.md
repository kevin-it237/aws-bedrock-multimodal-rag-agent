# Terraform Infrastructure Documentation

This document explains **what** each piece of infrastructure does and **why** it's designed this way.

---

## Architecture Overview

```
                                 Internet
                                     │
                                     ▼
┌────────────────────────────────────────────────────────────────────────────┐
│                                   VPC                                       │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        PUBLIC SUBNETS                                │   │
│   │   - NAT Gateways (enable private subnet internet access)            │   │
│   │   - Route: 0.0.0.0/0 → Internet Gateway                             │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                     │                                       │
│                                     ▼ NAT                                   │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        PRIVATE SUBNETS                               │   │
│   │                                                                      │   │
│   │   ┌──────────────┐    ┌──────────────┐    ┌──────────────────────┐  │   │
│   │   │   Lambda     │    │    Aurora    │    │      DynamoDB        │  │   │
│   │   │  Functions   │───▶│  PostgreSQL  │    │   (via VPC Endpoint) │  │   │
│   │   └──────────────┘    └──────────────┘    └──────────────────────┘  │   │
│   │                                                                      │   │
│   │   Route: 0.0.0.0/0 → NAT Gateway                                    │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
│   ┌─────────────────────────────────────────────────────────────────────┐   │
│   │                        VPC ENDPOINTS                                 │   │
│   │   - S3 Gateway Endpoint                                             │   │
│   │   - DynamoDB Gateway Endpoint                                       │   │
│   └─────────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────────────────────┐
                    │           S3 Buckets                │
                    │   (Outside VPC - accessed via       │
                    │    endpoint or public AWS APIs)     │
                    └─────────────────────────────────────┘
```

---

## File by File Explanation

### providers.tf

**What:** Configures Terraform to use AWS and sets up data sources for account/region info.

**Why:**
- We need the account ID and region dynamically for ARN construction
- Default tags ensure all resources are consistently tagged
- Version constraints prevent breaking changes from provider updates

---

### vpc.tf

**What:** Creates an isolated network with public and private subnets.

#### Public vs Private Subnets

| Aspect | Public Subnet | Private Subnet |
| ------ | ------------- | -------------- |
| Internet Access | Direct via Internet Gateway | Indirect via NAT Gateway |
| Public IP | Resources can have public IPs | No public IPs possible |
| Inbound from Internet | Allowed (if security group permits) | Blocked at network level |
| Use Case | NAT Gateways, Load Balancers | Databases, Lambda, internal services |

**Why this separation?**

Aurora and Lambda are in **private subnets** because:
- Databases should never be directly accessible from the internet
- Lambda functions don't need inbound internet access
- This adds a network-level security layer beyond just security groups

The **NAT Gateway** sits in the public subnet and allows private resources to make outbound connections (e.g., Lambda calling AWS APIs) without exposing them to inbound traffic.

#### VPC Endpoints

**What:** Direct private connections to S3 and DynamoDB without going through the internet.

**Why:**
- Traffic stays within AWS network (faster, more secure)
- Reduces NAT Gateway data processing costs
- Lambda in private subnets can access S3/DynamoDB without NAT

```
Without Endpoint:  Lambda → NAT Gateway → Internet → S3
With Endpoint:     Lambda → VPC Endpoint → S3 (private AWS network)
```

#### Security Groups

**What:** Virtual firewalls that control traffic at the instance level.

| Security Group | Inbound | Outbound | Why |
| -------------- | ------- | -------- | --- |
| Lambda SG | None | All | Lambda initiates connections, never receives them |
| Aurora SG | Port 5432 from Lambda SG only | All | Only Lambda can connect to the database |

**Why reference security groups instead of IP ranges?**
- Lambda IPs are dynamic (they change)
- Security group references are dynamic - if Lambda scales, new instances automatically get access
- More maintainable than hardcoding CIDR blocks

---

### aurora.tf

**What:** Creates a PostgreSQL-compatible database cluster.

#### Why Aurora over regular RDS?

- **Storage auto-scaling:** No need to provision disk size upfront
- **Replication:** Up to 15 read replicas with minimal lag
- **Failover:** Automatic failover in ~30 seconds
- **Compatibility:** Drop-in replacement for PostgreSQL

#### Why Secrets Manager for credentials?

```
Without Secrets Manager:
  - Password in Terraform state (security risk)
  - Password in Lambda environment variables (visible in console)
  - Manual rotation is error-prone

With Secrets Manager:
  - Password never exposed in state or env vars
  - Lambda retrieves password at runtime
  - Automatic rotation possible
  - Audit trail of access
```

#### Subnet Group

**What:** Tells Aurora which subnets it can use.

**Why:** Aurora needs at least 2 subnets in different AZs for high availability. Even with one instance, Aurora requires this for potential failover.

---

### dynamodb.tf

**What:** Creates NoSQL tables for fast key-value lookups.

#### Why both Aurora AND DynamoDB?

| Use Case | Best Choice | Why |
| -------- | ----------- | --- |
| Complex queries, joins, transactions | Aurora | SQL is designed for relational data |
| Simple key lookups (get customer by ID) | DynamoDB | Single-digit millisecond response |
| High-volume session storage | DynamoDB | Scales automatically, built-in TTL |
| Reporting, analytics | Aurora | Better for aggregations |

In this chatbot:
- **DynamoDB:** Fast customer lookups, transaction history by customer ID, session storage
- **Aurora:** Complex queries, reporting, data that needs joins

#### Global Secondary Indexes (GSI)

**What:** Alternative ways to query the data.

**Why:** DynamoDB requires you to know the partition key. GSIs let you query by other attributes.

```
customer_accounts table:
  Primary Key: customer_id     → Get customer by ID
  GSI: email                   → Get customer by email

transactions table:
  Primary Key: customer_id + transaction_id  → Get specific transaction
  GSI: customer_id + transaction_date        → Get transactions sorted by date
```

#### TTL (Time To Live)

**What:** Automatic deletion of old records.

**Why:** Chat sessions and old transactions don't need to live forever. TTL:
- Reduces storage costs
- Keeps tables performant
- Handles cleanup automatically (no cron jobs needed)

---

### s3.tf

**What:** Creates buckets for document storage.

#### Knowledge Base Bucket Structure

```
s3://bucket/
├── faqs/           # FAQ markdown files
├── policies/       # Company policy documents
├── product-docs/   # Technical documentation
└── images/         # Product images (for multimodal embeddings)
```

**Why this structure?**
- Bedrock Knowledge Base can ingest entire folders
- Logical separation makes updates easier
- You can sync specific folders without re-indexing everything

#### Bucket Policy for Bedrock

**What:** Grants the Bedrock service permission to read documents.

**Why:** Bedrock Knowledge Base runs in AWS's infrastructure, not your account. It needs explicit permission to access your S3 bucket. The policy uses:
- Service principal (`bedrock.amazonaws.com`) - only Bedrock service
- Source account condition - only YOUR account's Bedrock, not others

```json
{
  "Principal": { "Service": "bedrock.amazonaws.com" },
  "Condition": {
    "StringEquals": { "aws:SourceAccount": "YOUR_ACCOUNT_ID" }
  }
}
```

#### Why Versioning?

- Recover from accidental deletions
- Roll back bad document updates
- Bedrock can reference specific versions

---

### iam.tf

**What:** Creates roles and permissions for services to interact.

#### How IAM Roles Work

```
┌─────────────────┐         ┌─────────────────┐
│    Service      │         │    IAM Role     │
│   (Lambda)      │────────▶│                 │
│                 │ assumes │  Trust Policy:  │
│                 │         │  "Lambda can    │
│                 │         │   assume this"  │
│                 │         │                 │
│                 │         │  Permissions:   │
│                 │         │  "Can access    │
│                 │         │   DynamoDB"     │
└─────────────────┘         └─────────────────┘
```

#### Lambda Execution Role

**Trust Policy:** Lambda service can assume this role

**Permissions:**
| Permission | Why |
| ---------- | --- |
| CloudWatch Logs | Lambda needs to write logs |
| VPC Access | Lambda runs inside VPC, needs ENI permissions |
| DynamoDB tables | Read/write customer data |
| Secrets Manager | Retrieve Aurora credentials |

**Why not just give Lambda admin access?**
Principle of least privilege - if Lambda is compromised, the attacker can only access what Lambda needs, not your entire AWS account.

#### Bedrock Agent Role

**Trust Policy:** Only Bedrock service can assume this role

**Permissions:**
| Permission | Why |
| ---------- | --- |
| InvokeModel (Claude, Titan) | Agent needs to call the LLM |
| InvokeFunction (Lambda) | Agent triggers action groups |
| Retrieve (Knowledge Base) | Agent queries the knowledge base |

#### Bedrock Knowledge Base Role

**Trust Policy:** Only Bedrock service can assume this role

**Permissions:**
| Permission | Why |
| ---------- | --- |
| S3 GetObject/ListBucket | Read documents to embed |
| InvokeModel (Titan Embeddings) | Generate vector embeddings |
| OpenSearch Serverless | Store and query embeddings |

---

### lambda.tf

**What:** Creates serverless functions that the Bedrock Agent calls.

#### Why Lambda for Action Groups?

Bedrock Agents can't directly query databases. They need an intermediary:

```
User: "What's my balance?"
         │
         ▼
┌─────────────────┐
│  Bedrock Agent  │ ──▶ Understands intent, extracts customer_id
└─────────────────┘
         │
         ▼
┌─────────────────┐
│     Lambda      │ ──▶ Queries DynamoDB with customer_id
└─────────────────┘
         │
         ▼
┌─────────────────┐
│    DynamoDB     │ ──▶ Returns balance: $15,000
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Bedrock Agent  │ ──▶ Formats response for user
└─────────────────┘
```

**Why not direct database access?**
- Security: Agent can't run arbitrary SQL
- Control: Lambda validates inputs, formats outputs
- Flexibility: Can add logging, rate limiting, transformations

#### Lambda in VPC

**What:** Lambda runs inside your private subnets.

**Why:**
- Can access Aurora (which is also in private subnets)
- Uses VPC endpoints for DynamoDB/S3 (no NAT needed for these)
- Security groups control what Lambda can talk to

**Trade-off:** Cold starts are slightly slower in VPC (~1-2 seconds extra).

#### Lambda Permission for Bedrock

```hcl
resource "aws_lambda_permission" "account_lookup_bedrock" {
  principal  = "bedrock.amazonaws.com"
  action     = "lambda:InvokeFunction"
  source_arn = "arn:aws:bedrock:...:agent/*"
}
```

**What:** Allows Bedrock to invoke the Lambda function.

**Why:** By default, nothing can invoke your Lambda. This explicitly grants Bedrock's agent service permission. The `source_arn` restricts it to agents in your account only.

---

### outputs.tf

**What:** Exports resource identifiers for use in the Bedrock console.

**Why outputs matter:**

When you configure Bedrock in the console, you need to paste:
- IAM Role ARNs (for Knowledge Base and Agent)
- Lambda ARNs (for Action Groups)
- S3 bucket name (for data source)

Outputs make these values easy to copy without digging through the AWS console.

---

## Design Decisions Summary

| Decision | Alternatives | Why This Choice |
| -------- | ------------ | --------------- |
| Private subnets for databases | Public subnet with security groups | Network-level isolation, defense in depth |
| NAT Gateway | NAT Instance | Managed service, higher availability, scales automatically |
| VPC Endpoints | Route through NAT | Lower latency, lower cost, traffic stays private |
| Aurora over RDS | Standard PostgreSQL RDS | Auto-scaling storage, faster failover, better replication |
| DynamoDB + Aurora | Single database | Right tool for each job - fast lookups vs complex queries |
| Secrets Manager | Environment variables | Secure, auditable, rotatable credentials |
| Lambda in VPC | Lambda outside VPC | Required to access Aurora, provides network isolation |
| Least-privilege IAM | Broad permissions | Limits blast radius if compromised |

---

## Variables Reference

| Variable | What It Controls |
| -------- | ---------------- |
| `aws_region` | Where resources are deployed |
| `project_name` | Prefix for all resource names |
| `vpc_cidr` | IP address range for the VPC |
| `availability_zones` | Which AZs to use (need 2+ for Aurora) |
| `aurora_instance_class` | Database compute size |
| `dynamodb_billing_mode` | Pay-per-request vs provisioned capacity |
| `lambda_timeout` | Max execution time before Lambda is killed |
| `lambda_memory_size` | More memory = more CPU = faster but costlier |
