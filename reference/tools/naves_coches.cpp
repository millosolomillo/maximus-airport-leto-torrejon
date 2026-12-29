// Vehiculos aparcados de la parcela del museo del Ala 12. Son del juego base y encienden los faros solos al ponerse el sol, sin
// que haya forma de apagarlos: por eso este modulo los pone de dia, los retira al anochecer y los devuelve al amanecer.
// Lo compila naves_coches.py, que escribe COCHES. Sigue la idea de fighter_aircraft.cpp.
#include <MSFS/MSFS.h>
#include <MSFS/MSFS_WindowsTypes.h>
#include <SimConnect.h>
#include <math.h>

struct Sitio { const char* titulo; double lat, lon, rumbo; };
static const Sitio COCHES[] = {
#include "naves_coches.inc"
};
static const int N = sizeof(COCHES) / sizeof(COCHES[0]);

static const double DIA = 1.0, NOCHE = 0.5;                       // grados del sol. Visto en el simulador: a +0,3 siguen apagados y a -1,6 ya estan encendidos
static const double CERCA = 2500, LEJOS = 3000;                   // metros del avion a la parcela: mas lejos no se distinguen y no se gasta en ellos
static const int POR_SEGUNDO = 8, REPASO = 15, ESPERA = 20, INTENTOS = 3;

enum { DEF_AVION, DEF_SITIO };
enum { EV_QUIETO, EV_FRENO };
enum { PIDE_AVION = 1, PIDE_CREAR = 1000, PIDE_QUITAR = 2000, PIDE_REPASO = 3000 };
enum Estado { AUSENTE, PEDIDO, PUESTO };

struct Coche { Estado estado; DWORD objeto, paquete; int intentos, desde; bool responde; };
static Coche coches[N];
static HANDLE sim = 0;
static int segundos = 0;
static bool hay = false;

static double altura_del_sol(double dia, double hora, double lat, double lon)
{
	const double R = M_PI / 180;
	double d = -23.44 * R * cos(R * (360 / 365.24 * (dia + 10) + 1.914 * sin(R * 360 / 365.24 * (dia - 2))));
	double b = R * 360 / 365 * (dia - 81), minutos = 9.87 * sin(2 * b) - 7.53 * cos(b) - 1.5 * sin(b);
	double h = R * 15 * (hora + lon / 15 + minutos / 60 - 12);
	return asin(sin(lat * R) * sin(d) + cos(lat * R) * cos(d) * cos(h)) / R;
}

static void quitar(int i)
{
	SimConnect_AIRemoveObject(sim, coches[i].objeto, PIDE_QUITAR + i);
	coches[i].estado = AUSENTE;
}

static void crear(int i)
{
	SIMCONNECT_DATA_INITPOSITION p;
	p.Latitude = COCHES[i].lat;
	p.Longitude = COCHES[i].lon;
	p.Altitude = p.Pitch = p.Bank = 0;
	p.Heading = COCHES[i].rumbo;
	p.OnGround = 1;
	p.Airspeed = 0;
	SimConnect_AICreateSimulatedObject(sim, COCHES[i].titulo, p, PIDE_CREAR + i);
	SimConnect_GetLastSentPacketID(sim, &coches[i].paquete);
	coches[i].estado = PEDIDO;
	coches[i].desde = segundos;
}

// sin esto ruedan solos varios metros por minuto
static void sujetar(DWORD objeto)
{
	SimConnect_TransmitClientEvent(sim, objeto, EV_QUIETO, 1, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
	SimConnect_TransmitClientEvent(sim, objeto, EV_FRENO, 1, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
}

static void cada_segundo(double lat, double lon, double hora, double dia)
{
	segundos++;
	const Sitio& s = COCHES[0];
	double norte = (lat - s.lat) * 111050, este = (lon - s.lon) * 111320 * cos(s.lat * M_PI / 180), lejos = sqrt(norte * norte + este * este);
	double sol = altura_del_sol(dia, hora, s.lat, s.lon);
	if (hay && (sol < NOCHE || lejos > LEJOS)) hay = false;
	else if (!hay && sol > DIA && lejos < CERCA)
	{
		hay = true;
		for (int i = 0; i < N; i++) coches[i].intentos = 0;
	}
	int nuevos = 0;
	for (int i = 0; i < N; i++)
	{
		Coche& c = coches[i];
		if (c.estado == PUESTO)
		{
			if (!hay) quitar(i);
			else if (segundos - c.desde >= REPASO)
			{
				if (!c.responde) quitar(i);                        // un vuelo nuevo los borra sin avisar
				else
				{
					c.responde = false;
					c.desde = segundos;
					sujetar(c.objeto);
					SimConnect_RequestDataOnSimObject(sim, PIDE_REPASO + i, DEF_SITIO, c.objeto, SIMCONNECT_PERIOD_ONCE);
				}
			}
		}
		else if (c.estado == PEDIDO)
		{
			if (segundos - c.desde > ESPERA) { c.estado = AUSENTE; c.intentos++; }
		}
		else if (hay && c.intentos < INTENTOS && nuevos < POR_SEGUNDO) { crear(i); nuevos++; }
	}
}

static void CALLBACK recibir(SIMCONNECT_RECV* mensaje, DWORD, void*)
{
	switch (mensaje->dwID)
	{
	case SIMCONNECT_RECV_ID_ASSIGNED_OBJECT_ID:
	{
		SIMCONNECT_RECV_ASSIGNED_OBJECT_ID* m = (SIMCONNECT_RECV_ASSIGNED_OBJECT_ID*)mensaje;
		int i = (int)m->dwRequestID - PIDE_CREAR;
		if (i < 0 || i >= N) break;
		if (coches[i].estado != PEDIDO || !hay)
		{
			SimConnect_AIRemoveObject(sim, m->dwObjectID, PIDE_QUITAR + i);
			if (coches[i].estado == PEDIDO) coches[i].estado = AUSENTE;
			break;
		}
		coches[i].objeto = m->dwObjectID;
		coches[i].estado = PUESTO;
		coches[i].desde = segundos;
		coches[i].responde = true;
		coches[i].intentos = 0;
		sujetar(m->dwObjectID);
		break;
	}
	case SIMCONNECT_RECV_ID_EXCEPTION:
	{
		SIMCONNECT_RECV_EXCEPTION* m = (SIMCONNECT_RECV_EXCEPTION*)mensaje;
		for (int i = 0; i < N; i++)
			if (coches[i].estado == PEDIDO && coches[i].paquete == m->dwSendID) { coches[i].estado = AUSENTE; coches[i].intentos++; }
		break;
	}
	case SIMCONNECT_RECV_ID_SIMOBJECT_DATA:
	{
		SIMCONNECT_RECV_SIMOBJECT_DATA* m = (SIMCONNECT_RECV_SIMOBJECT_DATA*)mensaje;
		const double* d = (const double*)&m->dwData;
		int i = (int)m->dwRequestID - PIDE_REPASO;
		if (m->dwRequestID == PIDE_AVION) cada_segundo(d[0], d[1], d[2], d[3]);
		else if (i >= 0 && i < N) coches[i].responde = true;
		break;
	}
	}
}

extern "C" MSFS_CALLBACK void module_init(void)
{
	if (FAILED(SimConnect_Open(&sim, "LETO naves coches", 0, 0, 0, 0))) { sim = 0; return; }
	SimConnect_AddToDataDefinition(sim, DEF_AVION, "PLANE LATITUDE", "degrees");
	SimConnect_AddToDataDefinition(sim, DEF_AVION, "PLANE LONGITUDE", "degrees");
	SimConnect_AddToDataDefinition(sim, DEF_AVION, "ZULU TIME", "hours");
	SimConnect_AddToDataDefinition(sim, DEF_AVION, "ZULU DAY OF YEAR", "number");
	SimConnect_AddToDataDefinition(sim, DEF_SITIO, "PLANE LATITUDE", "degrees");
	SimConnect_MapClientEventToSimEvent(sim, EV_QUIETO, "FREEZE_LATITUDE_LONGITUDE_SET");
	SimConnect_MapClientEventToSimEvent(sim, EV_FRENO, "PARKING_BRAKE_SET");
	SimConnect_RequestDataOnSimObject(sim, PIDE_AVION, DEF_AVION, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SECOND);
	SimConnect_CallDispatch(sim, recibir, 0);
}

extern "C" MSFS_CALLBACK void module_deinit(void)
{
	if (!sim) return;
	for (int i = 0; i < N; i++)
		if (coches[i].estado == PUESTO) quitar(i);
	SimConnect_Close(sim);
}
