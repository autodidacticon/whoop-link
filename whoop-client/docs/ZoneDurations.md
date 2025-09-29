# ZoneDurations

Breakdown of time spent in each heart rate zone during the workout.

## Properties
Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**zone_zero_milli** | **int** | Duration in milliseconds spent in Zone 0 (very light activity) | 
**zone_one_milli** | **int** | Duration in milliseconds spent in Zone 1 (light activity) | 
**zone_two_milli** | **int** | Duration in milliseconds spent in Zone 2 (moderate activity) | 
**zone_three_milli** | **int** | Duration in milliseconds spent in Zone 3 (hard activity) | 
**zone_four_milli** | **int** | Duration in milliseconds spent in Zone 4 (very hard activity) | 
**zone_five_milli** | **int** | Duration in milliseconds spent in Zone 5 (maximum effort) | 

## Example

```python
from whoop_client.models.zone_durations import ZoneDurations

# TODO update the JSON string below
json = "{}"
# create an instance of ZoneDurations from a JSON string
zone_durations_instance = ZoneDurations.from_json(json)
# print the JSON string representation of the object
print ZoneDurations.to_json()

# convert the object into a dict
zone_durations_dict = zone_durations_instance.to_dict()
# create an instance of ZoneDurations from a dict
zone_durations_from_dict = ZoneDurations.from_dict(zone_durations_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


