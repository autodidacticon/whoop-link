# UserPledgeStats


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**total_pledges** | **int** | Total number of pledges created | 
**completed_pledges** | **int** | Number of completed pledges | 
**failed_pledges** | **int** | Number of failed pledges | 
**active_pledges** | **int** | Number of active pledges | 
**completion_rate** | **float** | Pledge completion rate (0-1) | 
**total_amount_pledged** | **decimal.Decimal** | Pledge amount in USD (decimal string for precision, min 0.01, max 10000) | 
**total_amount_lost** | **decimal.Decimal** | Total amount lost due to failed pledges | 

## Example

```python
from pledge_api.models.user_pledge_stats import UserPledgeStats

# TODO update the JSON string below
json = "{}"
# create an instance of UserPledgeStats from a JSON string
user_pledge_stats_instance = UserPledgeStats.from_json(json)
# print the JSON string representation of the object
print(UserPledgeStats.to_json())

# convert the object into a dict
user_pledge_stats_dict = user_pledge_stats_instance.to_dict()
# create an instance of UserPledgeStats from a dict
user_pledge_stats_from_dict = UserPledgeStats.from_dict(user_pledge_stats_dict)
```
[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)


