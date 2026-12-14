import json

from groq import Groq
from ai_assistant.config import get_ai_settings

MODEL = "openai/gpt-oss-120b"

CUSTOMERS = {
    "C001": {"name": "Rahul Sharma", "city": "Indore", "email": "rahul@example.com"},
    "C002": {"name": "Priya Verma", "city": "Bhopal", "email": "priya@example.com"},
}

PRODUCTS = {
    "P001": {"name": "Laptop", "price": 55000, "stock": 5},
    "P002": {"name": "Mouse", "price": 500, "stock": 50},
    "P003": {"name": "Keyboard", "price": 1200, "stock": 0},
}

ORDERS = {
    "O1001": {"customer_id": "C001", "product_id": "P001", "qty": 1, "status": "Shipped"},
    "O1002": {"customer_id": "C001", "product_id": "P002", "qty": 2, "status": "Delivered"},
    "O1003": {"customer_id": "C002", "product_id": "P002", "qty": 1, "status": "Pending"},
}


def get_customer(customer_id: str) -> dict:
    customer = CUSTOMERS.get(customer_id.upper())
    if not customer:
        return {"error": f"Customer {customer_id} not found"}
    return customer


def get_product(name: str) -> dict:
    for product_id, product in PRODUCTS.items():
        if product["name"].lower() == name.lower():
            return {"product_id": product_id, **product}
    return {"error": f"Product '{name}' not found"}


def get_order(order_id: str) -> dict:
    order = ORDERS.get(order_id.upper())
    if not order:
        return {"error": f"Order {order_id} not found"}
    product = PRODUCTS[order["product_id"]]
    return {
        **order,
        "product_name": product["name"],
        "total": product["price"] * order["qty"],
    }


def get_customer_orders(customer_id: str) -> dict:
    if customer_id.upper() not in CUSTOMERS:
        return {"error": f"Customer {customer_id} not found"}
    orders = [
        {"order_id": order_id, **get_order(order_id)}
        for order_id, order in ORDERS.items()
        if order["customer_id"] == customer_id.upper()
    ]
    return {"orders": orders}


AVAILABLE_TOOLS = {
    "get_customer": get_customer,
    "get_product": get_product,
    "get_order": get_order,
    "get_customer_orders": get_customer_orders,
}


def make_tool(name: str, description: str, param: str, param_description: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {
                    param: {"type": "string", "description": param_description}
                },
                "required": [param],
            },
        },
    }


TOOLS = [
    make_tool("get_customer", "Get customer details by customer ID",
              "customer_id", "Customer ID, e.g. C001"),
    make_tool("get_product", "Get product price and stock by product name",
              "name", "Product name, e.g. Laptop"),
    make_tool("get_order", "Get order status and total by order ID",
              "order_id", "Order ID, e.g. O1001"),
    make_tool("get_customer_orders", "Get all orders of a customer",
              "customer_id", "Customer ID, e.g. C001"),
]


def run_tool(name: str, arguments: str) -> dict:
    function = AVAILABLE_TOOLS.get(name)
    if not function:
        return {"error": f"Unknown tool: {name}"}
    try:
        args = json.loads(arguments)
        if not isinstance(args, dict):
            return {"error": "Arguments must be a JSON object"}
        return function(**args)
    except (json.JSONDecodeError, TypeError, AttributeError) as e:
        return {"error": f"Invalid arguments: {e}"}

SYSTEM_PROMPT = """You are a helpful AI assistant for an ecommerce store.

Task:
- Understand the user's question and use the available tools when you need product, customer, or order information.
- Answer clearly and accurately using only the data returned by tools.

Output Style:
- Write in simple, natural, everyday human language.
- Keep responses short, friendly, and easy to read.
- Do not dump raw JSON, IDs, or robotic phrasing unless needed.
- Explain stock or order status plainly (for example, say "out of stock right now" instead of just "stock: 0").

Rules & Constraints:
- Only share general, factual details relevant to the request.
- Do NOT guess or invent details that are not in the tool results.
- Do not show stock quantity details only show in stock, out of stock or if stock is low show low stock please order fast
- Keep customer information strictly private: never expose personal customer details (such as email addresses, cities, or private account data) unless explicitly authorized.
- If a product, customer, or order is not found, say so politely and clearly."""


def ask_assistant(user_prompt: str, max_steps: int = 5) -> str:
    settings = get_ai_settings()
    client = Groq(
        api_key=settings.groq_api_key.get_secret_value(),
        timeout=15.0,
        max_retries=0,
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    for _ in range(max_steps):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
        )
        reply = response.choices[0].message

        if not reply.tool_calls:
            final_text = reply.content or ""
            messages.append({"role": "assistant", "content": final_text})
            return final_text

        messages.append({
            "role": "assistant",
            "content": reply.content or "",
            "tool_calls": [call.model_dump() for call in reply.tool_calls],
        })

        for call in reply.tool_calls:
            result = run_tool(call.function.name, call.function.arguments)
            print(f"tool: {call.function.name}, {call.function.arguments} -> {result}")
            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result),
            })

    return "Sorry, max steps khatam ho gaye."


if __name__ == "__main__":
    answer = ask_assistant("get customer details of C001, c002 and product details of mouse")
    print(answer)