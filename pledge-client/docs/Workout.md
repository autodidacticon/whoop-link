# Workout


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **str** | Unique identifier for the workout | [optional] 
**user_id** | **int** | Whoop user ID | [optional] 
**created_at** | **datetime** | Timestamp when workout was created | [optional] 
**updated_at** | **datetime** | Timestamp when workout was last updated | [optional] 
**start** | **datetime** | Workout start time | [optional] 
**end** | **datetime** | Workout end time | [optional] 
**timezone_offset** | **str** | Timezone offset for the workout | [optional] 
**sport_id** | **int** | Sport/activity type identifier | [optional] 
**score_state** | **str** | Current scoring state of the workout | [optional] 
**score** | [**WorkoutScore**](WorkoutScore.md) |  | [optional] 

## Example

```python
from pledge_api.models.workout import Workout

# TODO update the JSON string below
json = "{}"
# create an instance of Workout from a JSON string
workout_instance = Workout.from_json(json)
# print the JSON string representation of the object
print(Workout.to_json())

# convert the object into a dict
workout_dict = workout_instance.to_dict()
# create an instance of Workout from a dict
workout_from_dict = Workout.from_dict(workout_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


