# WorkoutV2

A WHOOP workout activity with full details and scoring information

## Properties
Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **str** | Unique identifier for the workout activity | 
**v1_id** | **int** | Previous generation identifier for the activity. Will not exist past 09/01/2025 | [optional] 
**user_id** | **int** | The WHOOP User who performed the workout | 
**created_at** | **datetime** | The time the workout activity was recorded in WHOOP | 
**updated_at** | **datetime** | The time the workout activity was last updated in WHOOP | 
**start** | **datetime** | Start time bound of the workout | 
**end** | **datetime** | End time bound of the workout | 
**timezone_offset** | **str** | The user&#39;s timezone offset at the time the workout was recorded. Follows format for Time Zone Designator (TZD) - &#39;+hh:mm&#39;, &#39;-hh:mm&#39;, or &#39;Z&#39;. | 
**sport_name** | **str** | Name of the WHOOP Sport performed during the workout | 
**score_state** | **str** | &#x60;SCORED&#x60; means the workout activity was scored and the measurement values will be present. &#x60;PENDING_SCORE&#x60; means WHOOP is currently evaluating the workout activity. &#x60;UNSCORABLE&#x60; means this activity could not be scored for some reason - commonly because there is not enough user metric data for the time range. | 
**score** | [**WorkoutScore**](WorkoutScore.md) |  | [optional] 
**sport_id** | **int** | ID of the WHOOP Sport performed during the workout. Will not exist past 09/01/2025 | [optional] 

## Example

```python
from whoop_client.models.workout_v2 import WorkoutV2

# TODO update the JSON string below
json = "{}"
# create an instance of WorkoutV2 from a JSON string
workout_v2_instance = WorkoutV2.from_json(json)
# print the JSON string representation of the object
print WorkoutV2.to_json()

# convert the object into a dict
workout_v2_dict = workout_v2_instance.to_dict()
# create an instance of WorkoutV2 from a dict
workout_v2_from_dict = WorkoutV2.from_dict(workout_v2_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


