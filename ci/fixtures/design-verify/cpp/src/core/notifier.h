#pragma once
#include <string>

// 通知的抽象
class Notifier {
public:
    virtual ~Notifier() = default;
    virtual void notify(const std::string& message) = 0;
};
