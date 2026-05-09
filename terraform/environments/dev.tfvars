environment      = "dev"
aws_region       = "us-east-1"
oracle_schedule  = "rate(5 minutes)"
chainlink_node_url = "http://your-chainlink-node:6688"
chainlink_job_id   = "your-job-id"
oracle_policy_params = <<EOT
[
  { "productType": "weather", "fetchParams": { "lat": 19.076, "lon": 72.877, "location_name": "Mumbai" } },
  { "productType": "seismic", "fetchParams": { "lat": 35.689, "lon": 139.692, "radius_km": 300 } }
]
EOT
# Sensitive: TF_VAR_openweathermap_api_key, TF_VAR_flightaware_api_key, TF_VAR_chainlink_signing_key
