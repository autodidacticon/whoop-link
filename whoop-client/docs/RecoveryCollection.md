# RecoveryCollection

Paginated collection of recovery activities with next token for pagination

## Properties
Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**records** | [**List[Recovery]**](Recovery.md) | The collection of records in this page. | [optional] 
**next_token** | **str** | A token that can be used on the next request to access the next page of records. If the token is not present, there are no more records in the collection. | [optional] 

## Example

```python
from whoop_client.models.recovery_collection import RecoveryCollection

# TODO update the JSON string below
json = "{}"
# create an instance of RecoveryCollection from a JSON string
recovery_collection_instance = RecoveryCollection.from_json(json)
# print the JSON string representation of the object
print RecoveryCollection.to_json()

# convert the object into a dict
recovery_collection_dict = recovery_collection_instance.to_dict()
# create an instance of RecoveryCollection from a dict
recovery_collection_from_dict = RecoveryCollection.from_dict(recovery_collection_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


