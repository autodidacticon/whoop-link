# WorkoutCollection


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**records** | [**List[Workout]**](Workout.md) | Array of workout records | 
**next_token** | **str** | Pagination token for next page of results | [optional] 

## Example

```python
from pledge_api.models.workout_collection import WorkoutCollection

# TODO update the JSON string below
json = "{}"
# create an instance of WorkoutCollection from a JSON string
workout_collection_instance = WorkoutCollection.from_json(json)
# print the JSON string representation of the object
print(WorkoutCollection.to_json())

# convert the object into a dict
workout_collection_dict = workout_collection_instance.to_dict()
# create an instance of WorkoutCollection from a dict
workout_collection_from_dict = WorkoutCollection.from_dict(workout_collection_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


