#include "app/app.h"
#include "channels/email.h"
#include "channels/sms.h"

int main() {
    EmailNotifier email;
    SmsNotifier sms;
    App app({&email, &sms});
    app.run(shop::Order({1, 2}));
    return 0;
}
