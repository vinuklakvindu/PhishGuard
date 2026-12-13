"""Static seed content: lessons, quiz questions and demo scan URLs."""

LESSONS = [
    {
        "slug": "what-is-phishing",
        "title": "What is phishing?",
        "summary": "How attackers use look-alike websites to collect passwords and payments.",
        "reading_minutes": 2,
        "content": """Phishing is a type of online fraud. An attacker builds a website that imitates an organisation you trust, sends you a link to it, and waits for you to type in your details.

## How the link reaches you
- Email that claims your account is locked or a payment failed
- SMS about a parcel, a fine or a prize
- Social media and messaging apps, sometimes from a friend's hijacked account

## What they want
Passwords, card numbers, one-time codes and personal details. A single login can be reused to reach your email, and your email can reset almost everything else.

## The one habit that helps most
Do not sign in through a link you did not ask for. Open the app, or type the address yourself.""",
    },
    {
        "slug": "reading-a-url",
        "title": "Reading a link",
        "summary": "Find the part of an address that shows who really owns the website.",
        "reading_minutes": 3,
        "content": """A link has a scheme, a website name and a page address. In https://accounts.example.com/signin the website name is accounts.example.com.

## Read the name from the right
The owner is shown by the last part of the name, just before the first single slash. In paypal.com.secure-check.xyz the owner is secure-check.xyz. The words "paypal.com" at the front are only a subdomain anyone can create.

## Watch for these
- A string of numbers where a name should be
- An @ symbol: the browser ignores everything before it
- Extra words joined with hyphens, such as paypal-account-verify
- Swapped or added letters, such as rnicrosoft for microsoft

## On a phone
Press and hold a link to preview the full address before opening it.""",
    },
    {
        "slug": "https-and-the-padlock",
        "title": "What HTTPS does and does not mean",
        "summary": "Encryption protects the connection. It does not prove the site is honest.",
        "reading_minutes": 2,
        "content": """HTTPS encrypts what you send, so others on the network cannot read it.

## What it does not tell you
It does not tell you who is on the other end. Certificates are free and quick to get, so many phishing sites use HTTPS too.

## How to use it
- No HTTPS: do not type anything private
- HTTPS: necessary, but still check the website name""",
    },
    {
        "slug": "pressure-and-urgency",
        "title": "Pressure and urgency",
        "summary": "Recognise the messages designed to make you click before you think.",
        "reading_minutes": 2,
        "content": """Phishing works by hurrying you. People often fall for a phishing email within a minute of opening it.

## Common hooks
- "Your account will be closed today"
- "Unusual sign-in detected"
- "You have a refund waiting"
- "Your boss needs this urgently"

## What to do
Stop and check through a route you already trust: the official app, a phone number from the back of your card, or a colleague in person.""",
    },
    {
        "slug": "if-you-clicked",
        "title": "If you entered your details",
        "summary": "The steps to take, in order, after using a suspicious page.",
        "reading_minutes": 3,
        "content": """Act quickly. Early action limits the damage.

## Do this now
- Change the password on the real website, and anywhere you reused it
- Turn on two-factor authentication
- Call your bank if you gave card or account details
- Sign out of all other sessions in the account settings

## Then
Report the message to the organisation being imitated and, where available, to your national computer emergency response team. Watch your statements for a few weeks.""",
    },
]

# (url, is_phishing, explanation). Phishing examples use invented domains.
QUIZ = [
    (
        "https://www.wikipedia.org/wiki/Phishing",
        False,
        "The website name is wikipedia.org and the page address matches the topic.",
    ),
    (
        "http://secure-paypal-login.verify-acct.xyz/signin",
        True,
        "The owner is verify-acct.xyz, not PayPal. It also lacks HTTPS and uses pressure words.",
    ),
    (
        "https://github.com/login",
        False,
        "The word login is normal here because the website name really is github.com.",
    ),
    (
        "http://203.0.113.45/bank/update-password",
        True,
        "A bare IP address instead of a name, no HTTPS, and a request to update a password.",
    ),
    (
        "https://accounts.google.com/signin",
        False,
        "accounts is a subdomain of google.com, which is the real owner.",
    ),
    (
        "https://google.com.account-check.top/reset",
        True,
        "Reading from the right, the owner is account-check.top. google.com is only a prefix.",
    ),
    (
        "https://www.amazon.com@deals-today.click/offer",
        True,
        "Everything before the @ is ignored. The browser actually opens deals-today.click.",
    ),
    (
        "https://www.gov.uk/check-uk-visa",
        False,
        "gov.uk is restricted to UK government bodies, and the address is plain and readable.",
    ),
    (
        "https://rnicrosoft-support.com/password",
        True,
        "The letters r and n are imitating the m in Microsoft.",
    ),
    (
        "https://docs.python.org/3/tutorial/",
        False,
        "docs is a subdomain of python.org and the path is an ordinary documentation page.",
    ),
]

DEMO_URLS = [
    "https://google.com",
    "https://www.wikipedia.org/wiki/Computer_security",
    "http://93.184.216.34/secure-login/account-update",
    "https://github.com/login",
    "http://paypal.com.verify.ab12cd.xyz/login",
    "https://docs.python.org/3/",
    "http://secure-apple-signin.top/confirm",
    "https://bit.ly/3xYzAbC",
    "https://www.bbc.co.uk/news",
    "https://google.com.account-check.click/reset",
    "https://stackoverflow.com/questions",
    "http://www.netflix.com@billing-update.icu/pay",
    "https://www.sampath.lk/personal",
    "http://neverssl.com",
    "http://xn--pypal-4ve.tk/webscr",
]
