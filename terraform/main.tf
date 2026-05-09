terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.50"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "parametric-insurance"
      Component   = "oracle"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

# ── Reference shared infrastructure from the API repo ─────────────────────────
data "terraform_remote_state" "api" {
  backend = "s3"
  config = {
    bucket = "parametric-insurance-tfstate"
    key    = "api/${var.environment}/terraform.tfstate"
    region = var.aws_region
  }
}

locals {
  vpc_id             = data.terraform_remote_state.api.outputs.vpc_id
  private_subnet_ids = data.terraform_remote_state.api.outputs.private_subnet_ids
  lambda_sg_id       = data.terraform_remote_state.api.outputs.lambda_security_group_id
}

# ── Secrets: External API Keys ────────────────────────────────────────────────
resource "aws_kms_key" "oracle" {
  description         = "KMS key for oracle secrets (${var.environment})"
  enable_key_rotation = true
}

resource "aws_secretsmanager_secret" "oracle_api_keys" {
  name       = "parametric-insurance/oracle/api-keys/${var.environment}"
  kms_key_id = aws_kms_key.oracle.arn
}

resource "aws_secretsmanager_secret_version" "oracle_api_keys" {
  secret_id = aws_secretsmanager_secret.oracle_api_keys.id
  secret_string = jsonencode({
    openweathermap_key = var.openweathermap_api_key
    flightaware_key    = var.flightaware_api_key
    agriapi_key        = var.agriapi_key
    chainlink_signing_key = var.chainlink_signing_key
  })
}

# ── Lambda: Data Aggregator ───────────────────────────────────────────────────
module "lambda_aggregator" {
  source        = "./modules/lambda"
  function_name = "parametric-insurance-oracle-aggregator-${var.environment}"
  handler       = "src/aggregator/handler.lambda_handler"
  source_dir    = "${path.root}/../"
  timeout       = 120
  memory_size   = 512
  environment_vars = {
    ORACLE_API_KEYS_SECRET_ARN = aws_secretsmanager_secret.oracle_api_keys.arn
    CHAINLINK_NODE_URL         = var.chainlink_node_url
    CHAINLINK_JOB_ID           = var.chainlink_job_id
    ORACLE_POLICY_PARAMS       = var.oracle_policy_params
    ENVIRONMENT                = var.environment
    AWS_REGION                 = var.aws_region
  }
  vpc_id             = local.vpc_id
  subnet_ids         = local.private_subnet_ids
  security_group_ids = [local.lambda_sg_id]
  secret_arns        = [aws_secretsmanager_secret.oracle_api_keys.arn]
}

# ── EventBridge Scheduler → Aggregator ───────────────────────────────────────
module "eventbridge_oracle" {
  source      = "./modules/eventbridge"
  name        = "parametric-insurance-oracle-poll-${var.environment}"
  schedule    = var.oracle_schedule
  lambda_arn  = module.lambda_aggregator.function_arn
  lambda_name = module.lambda_aggregator.function_name
}
