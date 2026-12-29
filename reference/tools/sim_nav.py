"""Pregunta al simulador (solo lectura) que radioayudas y procedimientos tiene cargados para LETO."""
import ctypes as C, struct, time
sc = C.WinDLL(r"C:\MSFS 2024 SDK\SimConnect SDK\lib\SimConnect.dll")
h = C.c_void_p()
r = sc.SimConnect_Open(C.byref(h), b"navsim", None, 0, None, 0)
if r: raise SystemExit("no conecta %x" % (r & 0xffffffff))
F = {'d': 8, 'f': 4, 'i': 4, 's8': 8, 's64': 64}
VOR = [('VOR_LATITUDE','d'),('VOR_LONGITUDE','d'),('VOR_ALTITUDE','d'),('DME_LATITUDE','d'),('DME_LONGITUDE','d'),('DME_ALTITUDE','d'),
       ('GS_LATITUDE','d'),('GS_LONGITUDE','d'),('GS_ALTITUDE','d'),('TACAN_LATITUDE','d'),('TACAN_LONGITUDE','d'),('TACAN_ALTITUDE','d'),
       ('IS_NAV','i'),('IS_DME','i'),('IS_TACAN','i'),('HAS_GLIDE_SLOPE','i'),('FREQUENCY','i'),('TYPE','i'),('NAV_RANGE','f'),('MAGVAR','f'),
       ('LOCALIZER','f'),('GLIDE_SLOPE','f'),('NAME','s64'),('DME_BIAS','f'),('LS_CATEGORY','i')]
LEG = [('TYPE','i'),('FIX_ICAO','s8'),('FIX_REGION','s8'),('FIX_TYPE','i'),('FIX_LATITUDE','d'),('FIX_LONGITUDE','d'),('TURN_DIRECTION','i'),
       ('ORIGIN_ICAO','s8'),('THETA','f'),('RHO','f'),('COURSE','f'),('ROUTE_DISTANCE','f'),('APPROACH_ALT_DESC','i'),('ALTITUDE1','f'),('ALTITUDE2','f')]
AP = {0: ('AIRPORT', [('LATITUDE','d'),('LONGITUDE','d'),('ALTITUDE','d'),('MAGVAR','f'),('NAME64','s64'),('REGION','s8'),('TOWER_LATITUDE','d'),
        ('TOWER_LONGITUDE','d'),('TOWER_ALTITUDE','d'),('TRANSITION_ALTITUDE','f'),('N_RUNWAYS','i'),('N_FREQUENCIES','i'),('N_APPROACHES','i'),('N_DEPARTURES','i'),('N_ARRIVALS','i'),('N_HOLDING_PATTERNS','i')]),
      3: ('FREQUENCY', [('TYPE','i'),('FREQUENCY','i'),('NAME','s64')]),
      5: ('APPROACH', [('TYPE','i'),('SUFFIX','i'),('RUNWAY_NUMBER','i'),('FAF_ICAO','s8'),('FAF_REGION','s8'),('FAF_HEADING','f'),('FAF_ALTITUDE','f'),('MISSED_ALTITUDE','f'),('N_TRANSITIONS','i'),('N_FINAL_APPROACH_LEGS','i'),('N_MISSED_APPROACH_LEGS','i')]),
      6: ('APPROACH_TRANSITION', [('TYPE','i'),('IAF_ICAO','s8'),('IAF_ALTITUDE','f'),('NAME','s8'),('N_APPROACH_LEGS','i')]),
      7: ('APPROACH_LEG', LEG), 8: ('FINAL_APPROACH_LEG', LEG), 9: ('MISSED_APPROACH_LEG', LEG),
      10: ('DEPARTURE', [('NAME','s8'),('N_RUNWAY_TRANSITIONS','i'),('N_ENROUTE_TRANSITIONS','i'),('N_APPROACH_LEGS','i')]),
      11: ('ARRIVAL', [('NAME','s8'),('N_RUNWAY_TRANSITIONS','i'),('N_ENROUTE_TRANSITIONS','i'),('N_APPROACH_LEGS','i')]), 19: ('VOR', VOR)}
def add(d, s): sc.SimConnect_AddToFacilityDefinition(h, d, s.encode())
def fields(d, t):
    for n, _ in AP[t][1]: add(d, n)
add(1, 'OPEN VOR'); fields(1, 19); add(1, 'CLOSE VOR')
add(2, 'OPEN AIRPORT'); fields(2, 0)
add(2, 'OPEN FREQUENCY'); fields(2, 3); add(2, 'CLOSE FREQUENCY')
add(2, 'OPEN APPROACH'); fields(2, 5)
add(2, 'OPEN APPROACH_TRANSITION'); fields(2, 6); add(2, 'OPEN APPROACH_LEG'); fields(2, 7); add(2, 'CLOSE APPROACH_LEG'); add(2, 'CLOSE APPROACH_TRANSITION')
add(2, 'OPEN FINAL_APPROACH_LEG'); fields(2, 8); add(2, 'CLOSE FINAL_APPROACH_LEG')
add(2, 'OPEN MISSED_APPROACH_LEG'); fields(2, 9); add(2, 'CLOSE MISSED_APPROACH_LEG')
add(2, 'CLOSE APPROACH')
add(2, 'OPEN DEPARTURE'); fields(2, 10); add(2, 'CLOSE DEPARTURE')
add(2, 'OPEN ARRIVAL'); fields(2, 11); add(2, 'CLOSE ARRIVAL'); add(2, 'CLOSE AIRPORT')
Q = {}
def ask(i, d, ic, rg): Q[i] = ic + '/' + rg; sc.SimConnect_RequestFacilityData(h, d, i, ic.encode(), rg.encode())
for n, (a, b) in enumerate([('VTZ','LE'),('TJZ','LE'),('ITJA','LE'),('ITJA',''),('VTZ',''),('TJZ',''),('CJN','LE'),('BRA','LE')]): ask(100 + n, 1, a, b)
ask(200, 2, 'LETO', '')
p = C.c_void_p(); cb = C.c_uint32(); t0 = time.time(); pend = set(Q)
def val(b, o, k):
    if k[0] == 's': return b[o:o + F[k]].split(b'\0')[0].decode('latin1')
    v = struct.unpack_from('<' + k, b, o)[0]; return round(v, 7) if k == 'd' else round(v, 3) if k == 'f' else v
while time.time() - t0 < 15 and pend:
    if sc.SimConnect_GetNextDispatch(h, C.byref(p), C.byref(cb)): time.sleep(.02); continue
    b = C.string_at(p, cb.value); i = struct.unpack_from('<I', b, 8)[0]
    if i == 1: print('EXCEPCION', struct.unpack_from('<III', b, 12))
    elif i == 28:
        q, _, _, t, li, ix, ls = struct.unpack_from('<7I', b, 12)
        if t not in AP: print('tipo', t); continue
        o = 40; out = []
        for n, k in AP[t][1]: out.append('%s=%s' % (n, val(b, o, k))); o += F[k]
        print(Q[q], AP[t][0], '%d/%d' % (ix + 1, ls) if li else '', ' '.join(out))
    elif i == 29:
        q = struct.unpack_from('<I', b, 12)[0]; pend.discard(q); print('--fin', Q.get(q))
print('sin respuesta:', [Q[x] for x in pend]); sc.SimConnect_Close(h)
