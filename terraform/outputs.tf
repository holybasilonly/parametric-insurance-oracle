output "aggregator_lambda_arn"   { value = module.lambda_aggregator.function_arn }
output "oracle_api_secret_arn"  { value = aws_secretsmanager_secret.oracle_api_keys.arn }
