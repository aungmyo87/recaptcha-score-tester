# reCAPTCHA v3 Score Tester

A simple web app to test and verify reCAPTCHA v3 token scores.

## Setup

1. Deploy to Render
2. Add your Render domain to Google reCAPTCHA Admin
3. Get your Site Key and Secret Key
4. Set environment variables in Render:
   - `RECAPTCHA_SITE_KEY` - Your site key
   - `RECAPTCHA_SECRET_KEY` - Your secret key

## Endpoints

- `GET /` - Test page with reCAPTCHA
- `POST /api/verify` - Verify token and return score
- `POST /api/test-solver` - API endpoint for solver testing
