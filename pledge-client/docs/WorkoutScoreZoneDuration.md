# WorkoutScoreZoneDuration


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**zone_zero_milli** | **int** | Time in zone 0 (milliseconds) | [optional] 
**zone_one_milli** | **int** | Time in zone 1 (milliseconds) | [optional] 
**zone_two_milli** | **int** | Time in zone 2 (milliseconds) | [optional] 
**zone_three_milli** | **int** | Time in zone 3 (milliseconds) | [optional] 
**zone_four_milli** | **int** | Time in zone 4 (milliseconds) | [optional] 
**zone_five_milli** | **int** | Time in zone 5 (milliseconds) | [optional] 

## Example

```python
from pledge_api.models.workout_score_zone_duration import WorkoutScoreZoneDuration

# TODO update the JSON string below
json = "{}"
# create an instance of WorkoutScoreZoneDuration from a JSON string
workout_score_zone_duration_instance = WorkoutScoreZoneDuration.from_json(json)
# print the JSON string representation of the object
print(WorkoutScoreZoneDuration.to_json())

# convert the object into a dict
workout_score_zone_duration_dict = workout_score_zone_duration_instance.to_dict()
# create an instance of WorkoutScoreZoneDuration from a dict
workout_score_zone_duration_from_dict = WorkoutScoreZoneDuration.from_dict(workout_score_zone_duration_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


