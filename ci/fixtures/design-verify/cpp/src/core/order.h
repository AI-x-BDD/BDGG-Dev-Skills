#pragma once
#include <vector>

namespace shop {

enum class Priority { Low, High };

class Order {
public:
    explicit Order(std::vector<int> amounts) : amounts_(amounts) {}
    int total() const;

private:
    std::vector<int> amounts_;
};

}  // namespace shop
