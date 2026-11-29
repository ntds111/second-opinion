# prod.tfvars (handover from Globex platform team)
db_host        = "pg-orders-1.internal.globex.local"
db_auth        = "Kestrel-Harbor-42"
redis_dsn      = "redis://:cachePassDemo88@cache-01.internal.globex.local:6379/0"
public_dns     = "8.8.8.8"
owner_role_arn = "arn:aws:iam::123456789012:role/migration-ro"
