# Test Data Fixtures

This directory contains JSON fixtures for customizing mock WHOOP API responses.

## Available Fixtures

### User Profiles (`users.json`)
Customize user profile data returned by `/v1/user/profile/basic`.

**Structure:**
```json
{
  "users": [
    {
      "user_id": 12345,
      "email": "test@example.com",
      "first_name": "Test",
      "last_name": "User"
    }
  ]
}
```

### Cycles (`cycles.json`)
Customize physiological cycle data returned by `/v1/cycle`.

**Structure:**
```json
{
  "records": [
    {
      "id": 2000,
      "user_id": 12345,
      "created_at": "2025-01-08T06:00:00Z",
      "updated_at": "2025-01-08T06:00:00Z",
      "start": "2025-01-07T06:00:00Z",
      "end": "2025-01-08T06:00:00Z",
      "timezone_offset": "-05:00",
      "score_state": "SCORED",
      "score": {
        "strain": 14.2,
        "kilojoule": 9200,
        "average_heart_rate": 68,
        "max_heart_rate": 182
      }
    }
  ]
}
```

### Recoveries (`recoveries.json`)
Customize recovery data returned by `/v1/recovery`.

**Structure:**
```json
{
  "records": [
    {
      "cycle_id": 2000,
      "sleep_id": 3000,
      "user_id": 12345,
      "created_at": "2025-01-08T06:00:00Z",
      "updated_at": "2025-01-08T06:00:00Z",
      "score_state": "SCORED",
      "score": {
        "user_calibrating": false,
        "recovery_score": 72.0,
        "resting_heart_rate": 52,
        "hrv_rmssd_milli": 58.5,
        "spo2_percentage": 97.8,
        "skin_temp_celsius": 36.4
      }
    }
  ]
}
```

### Workouts (`workouts.json`)
Customize workout data returned by `/v1/workout`.

**Structure:**
```json
{
  "records": [
    {
      "id": 5000,
      "user_id": 12345,
      "created_at": "2025-01-08T13:45:00Z",
      "updated_at": "2025-01-08T13:45:00Z",
      "start": "2025-01-08T12:00:00Z",
      "end": "2025-01-08T13:00:00Z",
      "timezone_offset": "-05:00",
      "sport_id": 1,
      "score_state": "SCORED",
      "score": {
        "strain": 15.8,
        "average_heart_rate": 155,
        "max_heart_rate": 182,
        "kilojoule": 3200,
        "percent_recorded": 100.0,
        "distance_meter": 10000.0,
        "zone_duration": {
          "zone_zero_milli": 0,
          "zone_one_milli": 600000,
          "zone_two_milli": 1800000,
          "zone_three_milli": 1200000,
          "zone_four_milli": 0,
          "zone_five_milli": 0
        }
      }
    }
  ]
}
```

## Usage

1. **Automatic Loading**: The mock service automatically loads fixtures from this directory on each request
2. **Fallback Behavior**: If no fixture file exists, dynamically generated data will be used
3. **Customization**: Edit or create JSON files to match your test scenarios
4. **No Restart Required**: Changes to fixture files take effect immediately

## How It Works

- When an endpoint is called, the service first checks for a corresponding fixture file
- If found, the fixture data is loaded and returned
- If not found, the data generator creates realistic mock data on-the-fly
- Console logs show when fixtures are loaded: `✅ Loaded fixture: workouts.json`

## Common Sport IDs

For workout fixtures:
- `1` - Running
- `63` - Cycling
- `44` - Functional Fitness
- `71` - Swimming
- `52` - Walking

See the included example fixture files for complete reference implementations.
