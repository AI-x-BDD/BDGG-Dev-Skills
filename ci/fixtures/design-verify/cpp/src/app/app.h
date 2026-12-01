#pragma once
#include <vector>
#include "core/notifier.h"
#include "core/order.h"

class App {
public:
    explicit App(std::vector<Notifier*> notifiers) : notifiers_(notifiers) {}
    void run(const shop::Order& order);

private:
    std::vector<Notifier*> notifiers_;
};

int format_total(const shop::Order& order);
