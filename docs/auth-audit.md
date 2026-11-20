
# Authentication Security Audit

## Project
RV Tracker REST API

## 1. Password Hash Storage

Inspected an existing test account using the Flask shell.

### Flask shell commands

```python
from rv_tracker.models import User

user = User.query.filter_by(
    email="usera+1@example.com"
).first()

print({
    "id": user.id,
    "email": user.email,
    "password_hash": user.password_hash,
    "role": user.role,
    "created_at": user.created_at
})
```

### Actual database output

```python
{
    'id': 2,
    'email': 'usera+1@example.com',
    'password_hash': 'scrypt:32768:8:1$[REDACTED]',
    'role': 'user',
    'created_at': datetime.datetime(
        2026, 11, 17, 22, 7, 23, 251141
    )
}
```

### What this proves

The inspected database record stores a one-way
scrypt password hash instead of the plaintext password.

## 2. Incorrect Password Test

### Curl command (PowerShell)

```powershell
curl.exe -i -X POST "http://127.0.0.1:5000/auth/login" `
    -H "Content-Type: application/json" `
    -d '{\"email\":\"usera+1@example.com\",\"password\":\"WRONGPASSWORD\"}'
```

### Actual HTTP response

```http
HTTP/1.1 401 UNAUTHORIZED
Server: Werkzeug/3.1.9 Python/3.13.14
Date: Fri, 20 Nov 2026 21:16:20 GMT
Content-Type: application/json
Content-Length: 70
Connection: close

{"code":"invalid_credentials","message":"Invalid email or password."}
```

### What this proves

The API rejects an incorrect password with HTTP 401.
The application uses check_password_hash() to verify
passwords against stored hashes without decrypting them.

## Conclusion

Both authentication security checks passed:

1. The inspected user has a stored scrypt password hash.
2. An incorrect password was rejected with 401 Unauthorized.

No plaintext password or complete password hash is
included in this audit document.

