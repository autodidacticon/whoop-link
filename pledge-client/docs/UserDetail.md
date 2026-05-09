# UserDetail


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**id** | **int** | User ID | 
**username** | **str** | Username | 
**email** | **str** | User email | 
**whoop_user_id** | **str** | Whoop user ID | [optional] 
**whoop_connected** | **bool** | Whether Whoop device is connected | 
**created_at** | **datetime** | User creation timestamp | 
**updated_at** | **datetime** | User last update timestamp | 
**pledge_stats** | [**UserPledgeStats**](UserPledgeStats.md) |  | [optional] 

## Example

```python
from pledge_api.models.user_detail import UserDetail

# TODO update the JSON string below
json = "{}"
# create an instance of UserDetail from a JSON string
user_detail_instance = UserDetail.from_json(json)
# print the JSON string representation of the object
print(UserDetail.to_json())

# convert the object into a dict
user_detail_dict = user_detail_instance.to_dict()
# create an instance of UserDetail from a dict
user_detail_from_dict = UserDetail.from_dict(user_detail_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


