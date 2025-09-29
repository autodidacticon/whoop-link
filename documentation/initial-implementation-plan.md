## Plan
Lets generate an implementation plan for a web application with some backend processing components.

The plan should be organized into deployable components. Each component should have its own implementation plan. These sub-plans should be composed of incremental, consumable prompts for LLMs to implement and test.

### User Interface
The application exposes a user interface for end users to perform the following actions:

* register their fitness device. Initial implementation will use the Whoop V2 API but the application should contain generic device registration logic.

* pledge an amount of USD to perform a fitness/wellness activity by given date

* see all pledges and filter by their attributes

* see all users and their pledge rates

The user interface will default to the all pledges view. Links to login, registration, users, pledges , and pledge creation will be displayed in a collapsible menu at left. Pledge creation requires registration.

#### Registration Interface
Eventually, multiple devices will be supported.

Initially, Whoop will be supported as the sole registration method.

Use this reference:
https://developer.whoop.com/docs/developing/oauth

#### Pledge Creation Interface
Users within the 'pledge' interface will complete the following sentence:

I pledge X USD to B (fitness task) by C (future date, at least 24H in the future).

X USD will be populated by a text box that accepts only valid dollar amounts.

B 'fitness task' will be populated by a drop down of fitness tasks. Hovering over the tasks will produce a description.

C 'future date' will be populated by a date-time picker that accepts dates no sooner than 24H in the future and no later than 1 week in the future.

#### Pledge Browser
This view will display all pledges in a paginated table with the default sort by the latest and most expensive pledges.

#### User Browser
This view will display all users in a paginated table with the default sort by users with the higher pledge completion rate.

### Server Side Processing
At a configured interval, a rules engine will evaluate active pledges to determine if they have been completed or have expired.
Pledge activities will have a 1-1 relationship with their evaluation criterion.


