CREATE DATABASE TABLES AND SAMPLE DATA

-- Sample notification templates
INSERT INTO notification_templates (
    template_key, template_name, description, channel, 
    subject_template, body_template, required_variables, 
    optional_variables, category, is_active
) VALUES
(
    'welcome_email',
    'Welcome Email',
    'Welcome email for new users',
    'email',
    'Welcome to {{ service_name }}!',
    '<!DOCTYPE html>
<html>
<head><title>Welcome</title></head>
<body>
    <h1>Welcome {{ user_name }}!</h1>
    <p>Thank you for joining {{ service_name }}. We''re excited to have you on board!</p>
    <p>Get started by exploring our features.</p>
</body>
</html>',
    '["user_name", "service_name"]',
    '[]',
    'onboarding',
    true
),
(
    'transaction_created_email',
    'Transaction Created Email',
    'Email notification for new transactions',
    'email',
    'Transaction Created - ID: {{ transaction_id }}',
    '<!DOCTYPE html>
<html>
<head><title>Transaction Created</title></head>
<body>
    <h1>Transaction Created Successfully</h1>
    <p>Dear {{ user_name }},</p>
    <p>Your transaction has been created:</p>
    <ul>
        <li>Transaction ID: {{ transaction_id }}</li>
        <li>Amount: {{ amount }}</li>
        <li>Recipient: {{ recipient_email }}</li>
    </ul>
    <p>You will receive updates as your transaction progresses.</p>
</body>
</html>',
    '["user_name", "transaction_id", "amount", "recipient_email"]',
    '[]',
    'transaction',
    true
),
(
    'payment_completed_sms',
    'Payment Completed SMS',
    'SMS notification for completed payments',
    'sms',
    null,
    'Payment completed! Transaction ID: {{ transaction_id }}. Amount: {{ amount }}. Thank you for using our service.',
    '["transaction_id", "amount"]',
    '[]',
    'transaction',
    true
);

-- Sample notification preferences (these would normally be created when users register)
INSERT INTO notification_preferences (
    user_id, email_enabled, sms_enabled, push_enabled,
    transaction_alerts, payout_alerts, security_alerts,
    email_address, phone_number
) VALUES
(1, true, true, true, true, true, true, 'user1@example.com', '+8801234567890'),
(2, true, false, true, true, true, true, 'user2@example.com', null),
(3, false, true, false, false, true, true, null, '+8801234567891');
