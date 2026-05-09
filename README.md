# parametric-insurance-oracle

Parametric data feed service. Aggregates real-world data and pushes it to the Chainlink oracle network for on-chain consumption.

## Architecture

```
EventBridge Scheduler (every 5 min)
  → Data Aggregator Lambda
      → WeatherAdapter  (OpenWeatherMap API)
      → FlightAdapter   (FlightAware AeroAPI)
      → SeismicAdapter  (USGS Earthquake API)
      → CropAdapter     (AgriAPI / placeholder)
      → Chainlink Node HTTP API
          → OracleConsumer.sol.fulfillOracleRequest()
              → ClaimsProcessor.sol evaluates triggers
```

## Adding a new data source

1. Create `src/aggregator/adapters/mynewsource.py` extending `BaseAdapter`
2. Implement `fetch(params) -> list[DataPoint]`
3. Register the adapter in `handler.py`'s `_build_adapters()`
4. Add the API key to the Secrets Manager secret in `terraform/modules/secrets`

## Terraform

```bash
cd terraform
terraform init
terraform plan  -var-file environments/dev.tfvars
terraform apply -var-file environments/dev.tfvars
```

Sensitive vars (supply as env vars):
```bash
export TF_VAR_openweathermap_api_key="..."
export TF_VAR_flightaware_api_key="..."
export TF_VAR_chainlink_signing_key="..."
```
