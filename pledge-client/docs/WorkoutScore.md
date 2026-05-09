# WorkoutScore

Workout score data (null if not yet scored)

## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**strain** | **float** | Workout strain score | [optional] 
**average_heart_rate** | **int** | Average heart rate during workout (bpm) | [optional] 
**max_heart_rate** | **int** | Maximum heart rate during workout (bpm) | [optional] 
**kilojoule** | **float** | Energy expended in kilojoules | [optional] 
**percent_recorded** | **float** | Percentage of workout recorded | [optional] 
**distance_meter** | **float** | Distance covered in meters | [optional] 
**altitude_gain_meter** | **float** | Altitude gained in meters | [optional] 
**altitude_change_meter** | **float** | Net altitude change in meters | [optional] 
**zone_duration** | [**WorkoutScoreZoneDuration**](WorkoutScoreZoneDuration.md) |  | [optional] 

## Example

```python
from pledge_api.models.workout_score import WorkoutScore

# TODO update the JSON string below
json = "{}"
# create an instance of WorkoutScore from a JSON string
workout_score_instance = WorkoutScore.from_json(json)
# print the JSON string representation of the object
print(WorkoutScore.to_json())

# convert the object into a dict
workout_score_dict = workout_score_instance.to_dict()
# create an instance of WorkoutScore from a dict
workout_score_from_dict = WorkoutScore.from_dict(workout_score_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


