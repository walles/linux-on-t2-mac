# Fish version of Ubuntu's /etc/profile.d/debuginfod.sh, which fish doesn't
# read: lets gdb, sysprof etc. download debug symbols from the servers listed
# in /etc/debuginfod/*.urls, unless DEBUGINFOD_URLS is already set.
if not set -q DEBUGINFOD_URLS
    set -l urls (cat /etc/debuginfod/*.urls 2>/dev/null)
    if test -n "$urls"
        set -gx DEBUGINFOD_URLS (string join ' ' $urls)
    end
end
