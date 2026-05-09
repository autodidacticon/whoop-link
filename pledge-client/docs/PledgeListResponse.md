# PledgeListResponse


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**pledges** | [**List[Pledge]**](Pledge.md) |  | 
**pagination** | [**PaginationInfo**](PaginationInfo.md) |  | 

## Example

```python
from pledge_api.models.pledge_list_response import PledgeListResponse

# TODO update the JSON string below
json = "{}"
# create an instance of PledgeListResponse from a JSON string
pledge_list_response_instance = PledgeListResponse.from_json(json)
# print the JSON string representation of the object
print(PledgeListResponse.to_json())

# convert the object into a dict
pledge_list_response_dict = pledge_list_response_instance.to_dict()
# create an instance of PledgeListResponse from a dict
pledge_list_response_from_dict = PledgeListResponse.from_dict(pledge_list_response_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


