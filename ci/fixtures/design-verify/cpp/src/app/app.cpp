#include "app.h"
#include <string>

void App::run(const shop::Order& order) {
    for (auto* n : notifiers_) { n->notify(std::to_string(order.total())); }
}

int format_total(const shop::Order& order) {
    return order.total();
}
