# WorkoutCollection

Paginated collection of workout activities with next token for pagination

## Properties
Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**records** | [**List[WorkoutV2]**](WorkoutV2.md) | The collection of records in this page. | [optional] 
**next_token** | **str** | A token that can be used on the next request to access the next page of records. If the token is not present, there are no more records in the collection. | [optional] 

## Example

```python
from whoop_client.models.workout_collection import WorkoutCollection

# TODO update the JSON string below
json = "{}"
# create an instance of WorkoutCollection from a JSON string
workout_collection_instance = WorkoutCollection.from_json(json)
# print the JSON string representation of the object
print WorkoutCollection.to_json()

# convert the object into a dict
workout_collection_dict = workout_collection_instance.to_dict()
# create an instance of WorkoutCollection from a dict
workout_collection_from_dict = WorkoutCollection.from_dict(workout_collection_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


