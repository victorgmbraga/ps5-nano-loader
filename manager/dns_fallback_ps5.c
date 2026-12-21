// SPDX-License-Identifier: GPL-3.0-or-later
/* PS5 getaddrinfo() fallback when system DNS lookup returns EAI_FAIL.
 * Queries the PS5's configured primary/secondary DNS directly over UDP/53.
 * Pattern referenced from itsPLK/ps5-payload-manager (GPL-3.0). */

#include <arpa/inet.h>
#include <netdb.h>
#include <netinet/in.h>
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <time.h>
#include <unistd.h>

#include "dns_fallback.h"
#include "installer_support.h"

extern int sceNetCtlGetInfo(int code, void *info);

#define NET_CTL_INFO_PRIMARY_DNS   17
#define NET_CTL_INFO_SECONDARY_DNS 18
#define NET_CTL_INFO_BUFFER_SIZE   256
#define DNS_FALLBACK_TIMEOUT_SEC   2

int __real_getaddrinfo(const char *, const char *,
                       const struct addrinfo *, struct addrinfo **);

static int configured_dns_server(int code, struct in_addr *out) {
    char info[NET_CTL_INFO_BUFFER_SIZE];
    memset(info, 0, sizeof(info));
    if (sceNetCtlGetInfo(code, info) != 0) return -1;
    info[sizeof(info) - 1] = '\0';
    if (!inet_aton(info, out) || out->s_addr == INADDR_ANY) return -1;
    return 0;
}

static int query_server(const char *host, struct in_addr server, uint32_t *addr_out) {
    static unsigned int counter = 0;
    uint16_t id = (uint16_t)(((unsigned int)time(NULL) * 2654435761u) ^
                             (unsigned int)(uintptr_t)&id ^ ++counter);
    uint8_t packet[DNS_FALLBACK_MAX_PACKET];
    size_t len = manager_dns_build_query(host, id, packet, sizeof(packet));
    if (len == 0) return -1;

    int fd = socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) return -1;

    struct timeval timeout = { DNS_FALLBACK_TIMEOUT_SEC, 0 };
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_port = htons(53);
    addr.sin_addr = server;

    int rc = -1;
    if (setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout)) == 0 &&
        connect(fd, (struct sockaddr *)&addr, sizeof(addr)) == 0 &&
        send(fd, packet, len, 0) == (ssize_t)len) {
        for (int tries = 0; tries < 4 && rc != 0; tries++) {
            ssize_t got = recv(fd, packet, sizeof(packet), 0);
            if (got <= 0) break;
            rc = manager_dns_parse_a_response(packet, (size_t)got, id, addr_out);
        }
    }
    close(fd);
    return rc;
}

static int direct_lookup(const char *host, char *ip, size_t ip_size) {
    static const int codes[] = { NET_CTL_INFO_PRIMARY_DNS, NET_CTL_INFO_SECONDARY_DNS };
    for (size_t i = 0; i < sizeof(codes) / sizeof(codes[0]); i++) {
        struct in_addr server;
        uint32_t found = 0;
        if (configured_dns_server(codes[i], &server) != 0) continue;
        if (query_server(host, server, &found) != 0) continue;
        if (!inet_ntop(AF_INET, &found, ip, (socklen_t)ip_size)) return -1;
        return 0;
    }
    return -1;
}

int __wrap_getaddrinfo(const char *node, const char *service,
                       const struct addrinfo *hints, struct addrinfo **res) {
    int rc = __real_getaddrinfo(node, service, hints, res);
    if (rc != EAI_FAIL || !node || (hints && (hints->ai_flags & AI_NUMERICHOST))) {
        return rc;
    }
    struct in_addr numeric;
    if (inet_aton(node, &numeric)) return rc;

    char ip[INET_ADDRSTRLEN];
    if (direct_lookup(node, ip, sizeof(ip)) != 0) return rc;

    struct addrinfo numeric_hints;
    memset(&numeric_hints, 0, sizeof(numeric_hints));
    if (hints) {
        numeric_hints.ai_flags = hints->ai_flags;
        numeric_hints.ai_family = hints->ai_family;
        numeric_hints.ai_socktype = hints->ai_socktype;
        numeric_hints.ai_protocol = hints->ai_protocol;
    }
    numeric_hints.ai_flags |= AI_NUMERICHOST;
    return __real_getaddrinfo(ip, service, &numeric_hints, res);
}
