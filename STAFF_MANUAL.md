# Staff Manual

## 1. System Overview

The Online Restaurant Ordering System (OROS) is an API for managing restaurant orders and related information. It does not currently have a separate staff website. For the project demonstration, staff interact with the API through Swagger UI.

## 2. Intended Users

- **Store owner:** Reviews orders, payments, and sales information.
- **Restaurant staff:** Looks up and updates order information.
- **Customers:** Place orders and receive order information.

## Opening the API for the Demonstration

From the project root, run:

`uvicorn api.main:app --reload`

Then open Swagger UI:

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

## 4. Order Tasks

The following order endpoints are defined in the project:

| Action | Endpoint | Purpose |
|---|---|---|
| Place a guest order | `POST /orders/guest` | Creates an order without requiring a customer account. |
| Create an order | `POST /orders/` | Creates an order using the information requested by the API. |
| View all orders | `GET /orders/` | Returns the orders available in the system. |
| Look up an order | `GET /orders/{item_id}` | Returns the order matching the provided ID. |
| Update an order | `PUT /orders/{item_id}` | Updates the order matching the provided ID. |

### Place a Guest Order

1. In Swagger UI, open `POST /orders/guest`.
2. Select **Try it out**.
3. Enter the customer and order information requested in the form.
4. Select **Execute**.
5. Save the order ID or tracking number returned by the API.

### Look Up an Order

1. Open `GET /orders/{item_id}`.
2. Select **Try it out**.
3. Enter the order ID in the `item_id` field.
4. Select **Execute** to view the order information.

## 5. Payments

**To be completed after the payment updates are confirmed.**

Add the verified payment steps here, including how to create a payment, check an order’s payment status, and view the payment summary.

## 6. Sales and Analytics

**To be completed after the Sales and Analytics feature is implemented.**

Add the available sales reports, filters, and instructions for interpreting the results.

## 7. Troubleshooting

- **Swagger UI does not open:** Confirm the API is running and check the Swagger URL in the project setup instructions.
- **An order cannot be found:** Check that the order ID was entered correctly.
- **A request returns an error:** Review the required fields shown in Swagger UI and correct the request.

## 8. Change History

| Date | Change | Updated by |
|---|---|---|
| [Date] | Created the staff manual | [Name] |