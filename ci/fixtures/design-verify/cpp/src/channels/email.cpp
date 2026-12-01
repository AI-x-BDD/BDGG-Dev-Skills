#include "email.h"
#include <iostream>

void EmailNotifier::notify(const std::string& message) {
    std::cout << "email: " << message << "\n";
}
