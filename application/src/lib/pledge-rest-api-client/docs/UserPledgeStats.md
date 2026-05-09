# UserPledgeStats


## Properties

Name | Type | Description | Notes
------------ | ------------- | ------------- | -------------
**total_pledges** | **number** | Total number of pledges created | [default to undefined]
**completed_pledges** | **number** | Number of completed pledges | [default to undefined]
**failed_pledges** | **number** | Number of failed pledges | [default to undefined]
**active_pledges** | **number** | Number of active pledges | [default to undefined]
**completion_rate** | **number** | Pledge completion rate (0-1) | [default to undefined]
**total_amount_pledged** | **number** | Total amount pledged in USD | [default to undefined]
**total_amount_lost** | **number** | Total amount lost due to failed pledges | [default to undefined]

## Example

```typescript
import { UserPledgeStats } from './api';

const instance: UserPledgeStats = {
    total_pledges,
    completed_pledges,
    failed_pledges,
    active_pledges,
    completion_rate,
    total_amount_pledged,
    total_amount_lost,
};
```

[[Back to Model list]](../README.md#documentation-for-models) [[Back to API list]](../README.md#documentation-for-api-endpoints) [[Back to README]](../README.md)
