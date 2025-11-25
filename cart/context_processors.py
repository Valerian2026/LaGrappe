# cart/context_processors.py
def cart_count(request):
    cart = request.session.get("cart", {})
    return {"cart_count": sum(int(i["qty"]) for i in cart.values())}
