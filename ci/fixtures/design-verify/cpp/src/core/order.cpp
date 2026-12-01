#include "order.h"

namespace shop {

int Order::total() const {
    int sum = 0;
    for (int x : amounts_) { sum += x; }
    return sum;
}

}  // namespace shop
