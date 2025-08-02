# Payment Gateway System - User Story

## System Overview
A currency exchange and payout service that allows users in Bangladesh to convert BDT to foreign currencies and receive payments via PayPal, using SSLCommerz as the local payment processor.

## Main User Journey

### Sarah's Story: Freelancer Receiving International Payment

**Background:** Sarah is a freelance graphic designer from Dhaka who works with international clients. She needs to receive a $500 USD payment from her US-based client but wants it converted to BDT and deposited to her local account.

---

### 1. Account Setup & Onboarding

**As Sarah,** I want to create an account on the payment gateway platform so that I can start receiving international payments.

- Sarah visits the platform and registers with her email and creates a password
- The system creates her user profile with default settings (active user, notification preferences enabled)
- She receives a verification email and activates her account
- Her session is created with a secure token for future logins

### 2. PayPal Integration

**As Sarah,** I want to link my PayPal account so that I can receive payments from international clients.

- Sarah navigates to her profile settings and adds her PayPal email address
- The system stores her PayPal credentials (email and merchant ID if available)
- Initially, her PayPal account shows as "unverified" until the first successful transaction
- The system sets up default payment limits for her account based on user tier

### 3. Client Payment Request

**As Sarah,** I want to generate a payment request for my client so they can pay me in their local currency while I receive BDT.

- Sarah creates a new transaction request for $500 USD
- She enters her client's information and the requested amount
- The system:
  - Generates a unique internal transaction ID
  - Fetches the current USD to BDT exchange rate from the EXCHANGE_RATES table
  - Calculates the equivalent BDT amount (e.g., $500 × 110 = 55,000 BDT)
  - Creates a transaction record with status "PENDING"

### 4. Client Payment Processing

**As Sarah's client,** I want to pay the invoice amount so that Sarah receives her payment.

- The client receives a payment link and pays $500 USD through the platform
- The system processes the payment through SSLCommerz:
  - Creates SSLCommerz transaction ID and validation ID
  - Processes the card payment (captures card type and bank transaction ID)
  - Receives IPN (Instant Payment Notification) from SSLCommerz
  - Stores all payment gateway responses in the transaction record

### 5. Payment Validation & Processing

**As the system,** I need to validate the payment and process the payout automatically.

- SSLCommerz sends validation payload confirming the payment
- System updates transaction status to "COMPLETED"
- The received BDT amount and store commission are recorded
- Exchange rate used is locked in for this transaction

### 6. PayPal Payout

**As Sarah,** I want to receive my payment in my PayPal account promptly after the client pays.

- System initiates PayPal payout using admin PayPal credentials
- Sends $500 USD to Sarah's verified PayPal email
- Receives PayPal payout transaction ID and status
- Updates transaction with PayPal payout information
- Sarah's PayPal credentials are marked as "verified" after successful payout

### 7. Notifications & Tracking

**As Sarah,** I want to be notified about my payment status so I can track the transaction.

- System checks Sarah's notification preferences
- Sends email notifications for:
  - Payment received from client
  - PayPal payout initiated
  - PayPal payout completed
- Sarah can log into her dashboard to view transaction history and status

### 8. Limits Management

**As Sarah,** I want to understand my payment limits so I can plan my transactions accordingly.

- System tracks Sarah's daily, monthly, and yearly limits
- Updates her current usage after each successful transaction
- Prevents new transactions if limits are exceeded
- Resets counters based on the configured reset schedule

---

## International Payment from Bangladesh

### Rashid's Story: Making Overseas Payment

**Background:** Rashid is a business owner in Dhaka who needs to pay his overseas supplier $2,000 USD for imported goods. He wants to use his local BDT funds to make this international payment.

### 1. Payment Request Setup

**As Rashid,** I want to create an international payment request so I can pay my overseas supplier.

- Rashid logs into his verified account and selects "Send International Payment"
- He enters the payment details:
  - Recipient's PayPal email (his supplier's PayPal account)
  - Amount: $2,000 USD
  - Purpose: "Payment for imported electronics"
- The system:
  - Generates a unique internal transaction ID
  - Fetches current USD to BDT exchange rate (e.g., 1 USD = 110 BDT)
  - Calculates required BDT amount: $2,000 × 110 = 220,000 BDT
  - Adds service fees (e.g., 2% = 4,400 BDT)
  - Total BDT needed: 224,400 BDT

### 2. Payment Limits Verification

**As the system,** I need to verify that Rashid's payment doesn't exceed his limits.

- System checks Rashid's PAYMENT_LIMITS for USD transactions
- Verifies against daily limit (e.g., $5,000), monthly limit (e.g., $25,000), yearly limit (e.g., $100,000)
- Updates his current usage counters:
  - current_daily_used += $2,000
  - current_monthly_used += $2,000
  - current_yearly_used += $2,000
- Transaction proceeds if within limits, otherwise shows limit exceeded error

### 3. Local Payment Processing (BDT Collection)

**As Rashid,** I want to pay the BDT amount locally so the system can send USD internationally.

- System creates SSLCommerz payment session for 224,400 BDT
- Rashid is redirected to SSLCommerz payment page
- He pays using his local debit/credit card or mobile banking (bKash, Nagad, etc.)
- SSLCommerz processes the BDT payment and sends confirmation:
  - Updates transaction with sslcz_tran_id, sslcz_val_id
  - Records sslcz_received_bdt_amount (224,400 BDT)
  - Stores sslcz_ipn_payload and sslcz_validation_payload
  - Updates transaction status to "BDT_RECEIVED"

### 4. International Payout Processing

**As the system,** I need to send the USD payment to the overseas recipient.

- After successful BDT collection, system initiates PayPal payout
- Uses admin PayPal credentials to send $2,000 USD to supplier's PayPal email
- PayPal API responds with:
  - paypal_payout_tran_id
  - paypal_payout_status ("PENDING" → "SUCCESS")
  - Complete paypal_payout_payload
- Transaction status updated to "COMPLETED"

### 5. Confirmation and Documentation

**As Rashid,** I want to receive confirmation and documentation for my international payment.

- System sends notifications based on Rashid's preferences:
  - Email: "BDT payment received successfully"
  - Email: "USD payment sent to supplier"
  - Email: "Transaction completed with reference #TXN123456"
- Rashid receives:
  - Transaction receipt with exchange rate used
  - Payment confirmation with PayPal transaction ID
  - Invoice/receipt for accounting purposes

### 6. Supplier Confirmation

**As Rashid's supplier,** I want to receive the USD payment in my PayPal account.

- Supplier receives $2,000 USD in their PayPal account
- PayPal sends confirmation email to supplier
- Supplier can verify payment using the PayPal transaction ID provided by Rashid

### 7. Transaction Tracking and Support

**As Rashid,** I want to track my payment and get support if needed.

- Rashid can log in and view transaction status in real-time
- Transaction history shows:
  - BDT amount paid locally
  - USD amount sent internationally
  - Exchange rate applied
  - All transaction IDs for reference
- If issues arise, support team can track using internal_tran_id

---

## Bulk International Payments

### Corporate User Story: Monthly Supplier Payments

**As a corporate user,** I want to make multiple international payments efficiently.

- Upload CSV file with multiple supplier payment details
- System validates each payment against individual and corporate limits
- Processes bulk BDT collection through single SSLCommerz transaction
- Distributes individual USD payments to respective suppliers
- Provides consolidated reporting for accounting purposes

---

## Additional User Scenarios

### Admin Management Story

**As an admin,** I want to manage the system configuration so that the platform operates smoothly.

- Configure PayPal API credentials for processing payouts
- Set up SSLCommerz merchant account details
- Manage exchange rate API integration
- Monitor transaction volumes and success rates
- Adjust system settings like payment limits and fees

### Returning User Story

**As Sarah (returning user),** I want to quickly process new payments using my saved information.

- Log in using saved session or refresh token
- Use verified PayPal credentials from previous transactions
- Benefit from her established payment limits and verification status
- Access transaction history for accounting purposes

### Multi-Currency User Story

**As an advanced user,** I want to receive payments in different currencies based on my client's location.

- Set up payment requests for EUR, GBP, CAD, etc.
- System fetches appropriate exchange rates for each currency
- Maintains separate payment limits per currency if configured
- Tracks usage across all supported currencies

---

## Key System Benefits

1. **Seamless Currency Conversion**: Automatic BDT to foreign currency conversion with real-time rates
2. **Secure Payment Processing**: Integration with trusted local (SSLCommerz) and international (PayPal) payment processors
3. **Comprehensive Tracking**: Full transaction lifecycle monitoring and reporting
4. **Flexible Notifications**: Customizable alerts for different transaction events
5. **Robust Limits Management**: Configurable daily, monthly, and yearly transaction limits
6. **Session Security**: Secure authentication with session and refresh token management

This user story demonstrates how the database schema supports a complete payment gateway solution for international freelancers and businesses operating between Bangladesh and global markets.