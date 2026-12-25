/* AHJ1 args contain one escaped ArkhamDB meta string.
   Read only the top-level option_selected, never a card definition or notes. */
#include "arkham_hybrid.h"
static char raw[AH_JSON_LIMIT];
static int eq(const char *p, unsigned n, const char *s) {
    for (unsigned i=0;i<n;i++) if (!s[i] || p[i]!=s[i]) return 0;
    return !s[n];
}
static int selected(const char *p, unsigned n) {
    unsigned i=0, end=0, depth=0;
    while (i<n && p[i]!=':') i++;
    if (++i>=n || p[i++]!='"') return 0;
    while (i<n) {
        char c=p[i++];
        if (c=='"') break;
        if (c=='\\') {
            if (i>=n) return 0;
            c=p[i++];
            if (c=='t'||c=='r'||c=='n') c=' ';
        }
        raw[end++]=c;
    }
    int result=0;
    for (i=0;i<end;) {
        char c=raw[i++];
        if (c=='{'||c=='[') depth++;
        if (c=='}'||c==']') { if (!depth) return 0; depth--; }
        if (c!='"') continue;
        unsigned start=i;
        while (i<end && raw[i]!='"') {
            if (raw[i]=='\\') i++;
            i++;
        }
        if (i>=end) return 0;
        unsigned size=i++-start;
        if (depth!=1 || !eq(raw+start,size,"option_selected")) continue;
        while(i<end && raw[i]<=' ') i++;
        if (i>=end || raw[i++]!=':') continue;
        while(i<end && raw[i]<=' ') i++;
        if (result || i>=end || raw[i++]!='"') return 0;
        start=i;
        while(i<end && raw[i]!='"') i++;
        if(i>=end || i-start!=12 || !eq(raw+start,11,":marilyn:00")) return 0;
        result=raw[i-1]-'0';
        if(result<4 || result>7) return 0;
        i++;
    }
    return depth ? 0 : result;
}
#define ADD(n) AH_PUSH_JSON("[{\"tag\":\"AddCampaignCardToDeck\",\"contents\":[\"$id\",\"ShuffleIn\",\"$sig" #n "\"]}]")
static int32_t ah_json_call(uint32_t slot,uint32_t mode,const char *args,uint32_t len) {
    if(slot!=1 || mode!=AH_STEP) return 0;
    switch(selected(args,len)) {
        case 4:return ADD(4);
        case 5:return ADD(5);
        case 6:return ADD(6);
        case 7:return ADD(7);
        default:return AH_PUSH_JSON("[]");
    }
}
