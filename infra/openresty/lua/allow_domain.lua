-- Whitelist hostnames for ACME (Let's Encrypt): PLATFORM_ROOT_DOMAIN itself, and
-- "<shop>.<root>" for a shop that exists and was not refused (asked of the API).
-- Optional exact allowlist via ALLOW_ACME_EXTRA_DOMAINS=comma,separated,hosts

local _M = {}

local function split_csv(s)
    local out = {}
    if not s or s == "" then
        return out
    end
    for part in string.gmatch(s, "([^,]+)") do
        part = string.match(part, "^%s*(.-)%s*$")
        if part and part ~= "" then
            out[#out + 1] = part
        end
    end
    return out
end

-- Read when nginx loads this module: its workers have no environment.
local ROOT = string.lower(os.getenv("PLATFORM_ROOT_DOMAIN") or "")
local EXTRA = split_csv(os.getenv("ALLOW_ACME_EXTRA_DOMAINS"))

-- Docker's DNS: the resolver in nginx.conf is public and does not know the service name "api".
local DOCKER_DNS = "127.0.0.11"
local API_HOST, API_PORT = "api", 8000
local YES_SECONDS, NO_SECONDS = 300, 60
-- Any name under the root can be sent in a handshake. Only this many unknown ones are
-- asked of the API in a window for each client address, so they cannot load it or push
-- known shops out of the cache, and one sender cannot use up every other one's share.
local UNKNOWN_LIMIT, UNKNOWN_SECONDS = 30, 60

local function api_address()
    local resolver = require "resty.dns.resolver"
    local dns, err = resolver:new({ nameservers = { DOCKER_DNS }, retrans = 2, timeout = 1000 })
    if not dns then
        return nil, err
    end
    local answers, query_err = dns:query(API_HOST, { qtype = dns.TYPE_A })
    if not answers or answers.errcode then
        return nil, query_err or answers.errstr
    end
    for _, answer in ipairs(answers) do
        if answer.address then
            return answer.address
        end
    end
    return nil, "no address for " .. API_HOST
end

-- true or false from the API; nil when it cannot be asked.
local function ask_api(domain)
    local ok, answer, err = pcall(function()
        local address, dns_err = api_address()
        if not address then
            return nil, dns_err
        end
        local client = require("resty.http").new()
        client:set_timeout(2000)
        local res, req_err = client:request_uri(
            "http://" .. address .. ":" .. API_PORT .. "/v1/register/certificate-allowed",
            { query = { domain = domain }, headers = { Host = API_HOST } }
        )
        if not res or res.status ~= 200 then
            return nil, req_err or ("status " .. res.status)
        end
        return string.find(res.body, '"allowed"%s*:%s*true') ~= nil
    end)
    if not ok then
        ngx.log(ngx.ERR, "certificate check failed: ", answer)
        return nil
    end
    if answer == nil then
        ngx.log(ngx.ERR, "certificate check failed: ", err)
    end
    return answer
end

-- One count for each client. A renewal runs in a timer, with no client: nil.
local function unknown_key()
    local ok, address = pcall(function()
        return require("ngx.ssl").raw_client_addr()
    end)
    return ok and address and ("unknown-asked:" .. address) or nil
end

-- Cached, so that TLS handshakes do not reach the database each time.
local function shop_exists(domain)
    local cache = ngx.shared.shop_certs
    local key = "shop-cert:" .. domain
    local fresh = cache:get(key)
    if fresh ~= nil then
        return fresh
    end
    local known = cache:get("shop-known:" .. domain) == true
    local asked = not known and unknown_key()
    if asked and (cache:get(asked) or 0) >= UNKNOWN_LIMIT then
        return false
    end
    local answer = ask_api(domain)
    if answer == nil then
        -- The API is down: a shop that was known keeps its certificate.
        return known
    end
    cache:set(key, answer, answer and YES_SECONDS or NO_SECONDS)
    if answer then
        cache:set("shop-known:" .. domain, true)
    else
        cache:delete("shop-known:" .. domain)
        if asked then
            cache:incr(asked, 1, 0, UNKNOWN_SECONDS)
        end
    end
    return answer
end

function _M.check(domain)
    if not domain or domain == "" then
        return false
    end
    domain = string.lower(domain)

    if ROOT ~= "" and domain == ROOT then
        return true
    end

    for _, host in ipairs(EXTRA) do
        if domain == host then
            return true
        end
    end

    local suffix = "." .. ROOT
    if ROOT ~= "" and string.sub(domain, -#suffix) == suffix then
        return shop_exists(domain)
    end

    return false
end

return _M
