"""Seed content: a small but realistic analytics-warehouse catalog.

Each model carries columns (with descriptions), recorded test results and
direct lineage edges in both directions, so every screen renders real content
on first boot.
"""

SEED_USERS = (
    # (email, password, hours_ago_created) — the first entry is the demo account.
    ("cenius@cenius.ai", "cenius", 720),
    ("demo@lineagemap.dev", "demo1234", 240),
)

# Root models (nothing upstream) and leaf models (nothing downstream) are
# included on purpose so both empty-lineage states appear in the demo.
SEED_MODELS = (
    {
        "name": "stg_orders",
        "schema_name": "staging",
        "materialization": "view",
        "description": "One row per order from the commerce platform export, renamed and typed for downstream models.",
        "updated_hours_ago": 2,
        "columns": (
            ("order_id", "integer", "Primary key of an order in the source export."),
            ("customer_id", "integer", "Customer that placed the order; joins to stg_customers."),
            ("status", "text", "Order lifecycle status exactly as the platform reports it."),
            ("ordered_at", "timestamp", "UTC timestamp the order was created."),
            ("gross_cents", "integer", "Order total in cents before discounts and refunds."),
        ),
        "tests": (
            ("unique_stg_orders_order_id", "pass", "0 duplicate order_id values across 18,402 rows.", "order_id", 1),
            ("not_null_stg_orders_customer_id", "pass", "All 18,402 rows carry a customer_id.", "customer_id", 1),
            ("accepted_values_stg_orders_status", "warn", "1 unexpected value 'partially_refunded' on 7 rows.", "status", 2),
            ("relationships_stg_orders_customer_id", "fail", "112 orders reference customer ids missing from stg_customers.", "customer_id", 3),
        ),
    },
    {
        "name": "stg_customers",
        "schema_name": "staging",
        "materialization": "view",
        "description": "Customer records from the CRM export, one row per account.",
        "updated_hours_ago": 5,
        "columns": (
            ("customer_id", "integer", "Primary key of the customer in the CRM export."),
            ("email", "text", "Billing email captured at signup; absent for guest checkouts."),
            ("full_name", "text", "Customer name as entered in the CRM."),
            ("country_code", "text", "ISO-3166 alpha-2 country of the billing address."),
            ("created_at", "timestamp", "UTC timestamp the customer account was created."),
        ),
        "tests": (
            ("unique_stg_customers_customer_id", "pass", "0 duplicate customer_id values across 9,846 rows.", "customer_id", 4),
            ("not_null_stg_customers_email", "warn", "38 customers have no billing email.", "email", 6),
            ("accepted_values_stg_customers_country_code", "pass", "US, GB, DE, FR, NL, CA and AU all accepted.", "country_code", 4),
        ),
    },
    {
        "name": "stg_payments",
        "schema_name": "staging",
        "materialization": "view",
        "description": "Payment attempts from the payment processor, including refunds.",
        "updated_hours_ago": 26,
        "columns": (
            ("payment_id", "integer", "Primary key of the payment attempt."),
            ("order_id", "integer", "Order the payment belongs to."),
            ("method", "text", "Payment method: card, paypal, bank_transfer or gift_card."),
            ("amount_cents", "integer", "Captured amount in cents; negative for refunds."),
            ("paid_at", "timestamp", "UTC timestamp the payment was captured or refunded."),
            ("is_refunded", "boolean", "True when this attempt refunds an earlier payment."),
        ),
        "tests": (
            ("unique_stg_payments_payment_id", "pass", "0 duplicate payment_id values across 21,310 rows.", "payment_id", 25),
            ("not_null_stg_payments_order_id", "pass", "All 21,310 payments reference an order.", "order_id", 25),
            ("relationships_stg_payments_order_id", "warn", "3 payments reference orders that are not yet in stg_orders.", "order_id", 27),
        ),
    },
    {
        "name": "stg_events",
        "schema_name": "staging",
        "materialization": "view",
        "description": "Product analytics events emitted by the web app, one row per event.",
        "updated_hours_ago": 49,
        "columns": (
            ("event_id", "text", "Event id assigned by the collector."),
            ("customer_id", "integer", "Customer tied to the session; null for anonymous visits."),
            ("event_name", "text", "Event name such as page_view, add_to_cart or checkout_started."),
            ("occurred_at", "timestamp", "UTC timestamp the event was recorded."),
            ("properties", "json", "Raw event payload kept as JSON for later parsing."),
        ),
        "tests": (
            ("not_null_stg_events_event_id", "pass", "All 412,908 events have a collector id.", "event_id", 48),
            ("accepted_values_stg_events_event_name", "warn", "1 unexpected value 'checkout_resumed' on 214 events.", "event_name", 50),
        ),
    },
    {
        "name": "int_orders_enriched",
        "schema_name": "intermediate",
        "materialization": "view",
        "description": "Orders joined to their payments and customer attributes, with refunds netted out.",
        "updated_hours_ago": 8,
        "columns": (
            ("order_id", "integer", "Order key carried through from stg_orders."),
            ("customer_id", "integer", "Customer that placed the order."),
            ("customer_segment", "text", "Segment derived from country and lifetime spend."),
            ("status", "text", "Normalised status: paid, refunded, partially_refunded or open."),
            ("gross_cents", "integer", "Gross order value in cents."),
            ("paid_cents", "integer", "Net captured amount in cents after refunds."),
            ("is_fully_paid", "boolean", "True when paid_cents equals gross_cents."),
            ("ordered_at", "timestamp", "UTC timestamp the order was created."),
        ),
        "tests": (
            ("unique_int_orders_enriched_order_id", "pass", "0 duplicate order_id values across 18,290 rows.", "order_id", 7),
            ("not_null_int_orders_enriched_customer_segment", "warn", "4 orders resolve to an unclassified segment.", "customer_segment", 8),
            ("expression_is_true_int_orders_enriched_paid_non_negative", "fail", "Order 91822 has paid_cents of -2400.", "paid_cents", 9),
        ),
    },
    {
        "name": "int_customer_activity",
        "schema_name": "intermediate",
        "materialization": "incremental",
        "description": "Rolled-up web activity per customer, used to describe engagement.",
        "updated_hours_ago": 30,
        "columns": (
            ("customer_id", "integer", "Customer the activity belongs to."),
            ("first_seen_at", "timestamp", "First recorded event for the customer."),
            ("last_seen_at", "timestamp", "Most recent recorded event for the customer."),
            ("sessions_count", "integer", "Distinct web sessions in the last 90 days."),
        ),
        "tests": (
            ("unique_int_customer_activity_customer_id", "pass", "0 duplicate customer_id values across 7,410 rows.", "customer_id", 29),
            ("not_null_int_customer_activity_last_seen_at", "pass", "All 7,410 rows have a last_seen_at.", "last_seen_at", 29),
        ),
    },
    {
        "name": "fct_orders",
        "schema_name": "marts",
        "materialization": "incremental",
        "description": "Order-level fact table with revenue split into gross, net and refunded amounts.",
        "updated_hours_ago": 1,
        "columns": (
            ("order_key", "integer", "Surrogate key for the order fact."),
            ("order_id", "integer", "Natural order id from the commerce platform."),
            ("customer_key", "integer", "Foreign key to dim_customers."),
            ("ordered_date", "date", "Calendar date the order was placed."),
            ("status", "text", "Order status at the time the fact was built."),
            ("gross_revenue_cents", "integer", "Gross revenue in cents."),
            ("net_revenue_cents", "integer", "Net revenue in cents after refunds."),
            ("refund_cents", "integer", "Refunded amount in cents."),
        ),
        "tests": (
            ("unique_fct_orders_order_key", "pass", "0 duplicate order_key values across 18,290 rows.", "order_key", 1),
            ("not_null_fct_orders_customer_key", "pass", "All 18,290 rows resolve a customer_key.", "customer_key", 1),
            ("not_null_fct_orders_ordered_date", "pass", "All rows have an ordered_date.", "ordered_date", 2),
            ("expression_is_true_fct_orders_net_lte_gross", "fail", "1 order has net_revenue_cents greater than gross_revenue_cents.", "net_revenue_cents", 2),
        ),
    },
    {
        "name": "dim_customers",
        "schema_name": "marts",
        "materialization": "table",
        "description": "Customer dimension with segment, first order date and lifetime value in cents.",
        "updated_hours_ago": 6,
        "columns": (
            ("customer_key", "integer", "Surrogate key used by the fact tables."),
            ("customer_id", "integer", "Natural customer id from the CRM export."),
            ("email", "text", "Billing email for the customer."),
            ("full_name", "text", "Customer name as stored in the CRM."),
            ("country_code", "text", "ISO-3166 alpha-2 billing country."),
            ("customer_segment", "text", "Segment: enterprise, smb, consumer or unclassified."),
            ("first_order_at", "timestamp", "UTC timestamp of the customer's first order."),
            ("lifetime_value_cents", "integer", "Total net revenue in cents attributed to the customer."),
        ),
        "tests": (
            ("unique_dim_customers_customer_key", "pass", "0 duplicate customer_key values across 9,846 rows.", "customer_key", 5),
            ("not_null_dim_customers_customer_segment", "warn", "62 customers resolve to segment 'unclassified'.", "customer_segment", 6),
            ("accepted_values_dim_customers_customer_segment", "pass", "enterprise, smb, consumer and unclassified all accepted.", "customer_segment", 5),
        ),
    },
    {
        "name": "rpt_customer_lifetime_value",
        "schema_name": "marts",
        "materialization": "table",
        "description": "Reporting model with one row per customer: revenue, order counts and recent engagement.",
        "updated_hours_ago": 14,
        "columns": (
            ("customer_key", "integer", "Customer key shared with the other mart models."),
            ("customer_segment", "text", "Segment inherited from dim_customers."),
            ("orders_count", "integer", "Number of orders placed in the reporting window."),
            ("lifetime_revenue_cents", "integer", "Total net revenue in cents for the customer."),
            ("avg_order_value_cents", "numeric", "Mean net revenue per order, in cents."),
            ("last_order_at", "timestamp", "UTC timestamp of the customer's most recent order."),
            ("sessions_last_90d", "integer", "Web sessions in the last 90 days from int_customer_activity."),
        ),
        "tests": (
            ("unique_rpt_customer_lifetime_value_customer_key", "pass", "0 duplicate customer_key values across 8,905 rows.", "customer_key", 13),
            ("expression_is_true_rpt_customer_lifetime_value_avg", "pass", "avg_order_value_cents is within 1% of revenue divided by orders.", "avg_order_value_cents", 14),
            ("not_null_rpt_customer_lifetime_value_customer_segment", "pass", "Every row carries a segment value.", "customer_segment", 15),
        ),
    },
    {
        "name": "mart_revenue_monthly",
        "schema_name": "marts",
        "materialization": "table",
        "description": "Monthly revenue, refunds and active customer counts for finance reporting.",
        "updated_hours_ago": 20,
        "columns": (
            ("month", "date", "First day of the reporting month."),
            ("gross_revenue_cents", "integer", "Gross revenue in cents for the month."),
            ("net_revenue_cents", "integer", "Net revenue in cents after refunds."),
            ("refund_cents", "integer", "Refunded amount in cents for the month."),
            ("orders_count", "integer", "Orders placed during the month."),
            ("active_customers", "integer", "Distinct customers with at least one order in the month."),
        ),
        "tests": (
            ("unique_mart_revenue_monthly_month", "pass", "0 duplicate month values across 24 rows.", "month", 19),
            ("expression_is_true_mart_revenue_monthly_net_non_negative", "fail", "Month 2025-03 reports net revenue of -18,400 cents.", "net_revenue_cents", 21),
            ("not_null_mart_revenue_monthly_orders_count", "pass", "Every month has an order count.", "orders_count", 19),
        ),
    },
    {
        "name": "ops_fulfillment_daily",
        "schema_name": "marts",
        "materialization": "table",
        "description": "Daily fulfilment throughput: orders shipped, orders delayed and average days to ship.",
        "updated_hours_ago": 72,
        "columns": (
            ("fulfillment_date", "date", "Calendar date the shipments were dispatched."),
            ("orders_shipped", "integer", "Orders dispatched that day."),
            ("orders_delayed", "integer", "Orders that missed the promised ship date."),
            ("avg_days_to_ship", "numeric", "Mean days between order and dispatch."),
            ("carrier_count", "integer", "Distinct carriers used that day."),
        ),
        "tests": (
            ("unique_ops_fulfillment_daily_fulfillment_date", "pass", "0 duplicate fulfilment dates across 180 rows.", "fulfillment_date", 70),
            ("expression_is_true_ops_fulfillment_daily_avg_positive", "pass", "avg_days_to_ship is positive on every row.", "avg_days_to_ship", 71),
            ("not_null_ops_fulfillment_daily_carrier_count", "warn", "2 days have no recorded carrier.", "carrier_count", 73),
        ),
    },
)

# (upstream model, downstream model, target column on the downstream model)
SEED_EDGES = (
    ("stg_orders", "int_orders_enriched", "order_id"),
    ("stg_payments", "int_orders_enriched", "paid_cents"),
    ("stg_customers", "int_orders_enriched", "customer_id"),
    ("stg_events", "int_customer_activity", "customer_id"),
    ("int_orders_enriched", "fct_orders", "order_id"),
    ("stg_customers", "dim_customers", "customer_id"),
    ("int_orders_enriched", "dim_customers", "customer_segment"),
    ("dim_customers", "rpt_customer_lifetime_value", "customer_key"),
    ("fct_orders", "rpt_customer_lifetime_value", "lifetime_revenue_cents"),
    ("int_customer_activity", "rpt_customer_lifetime_value", "sessions_last_90d"),
    ("fct_orders", "mart_revenue_monthly", "month"),
    ("fct_orders", "ops_fulfillment_daily", "orders_shipped"),
)
