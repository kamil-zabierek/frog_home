"""Endpointy API, osobny moduł dla każdej funkcjonalności."""

from . import (
    auth,
    calendar,
    chores,
    live,
    products,
    recipe_categories,
    recipes,
    reminders,
    shopping,
    today,
    users,
    weather,
)

ROUTERS = [
    auth.router,
    users.router,
    shopping.router,
    products.router,
    chores.router,
    reminders.router,
    calendar.router,
    recipe_categories.router,
    recipes.router,
    weather.router,
    today.router,
    live.router,
]
