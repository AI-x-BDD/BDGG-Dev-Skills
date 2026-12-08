#pragma once
#include "../core/notifier.h"

class EmailNotifier final : public Notifier {
public:
    void notify(const std::string& message) override;
};
