#pragma once
#include "core/notifier.h"

/* 簡訊 */
struct SmsNotifier : public Notifier {
    void notify(const std::string& message) override { (void)message; }
};
