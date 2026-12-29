// Parked aircraft of the fighter apron. The simulator does not clear a stand for the user when the aircraft on it is scenery,
// so this module creates them itself and takes away the one whose stand the user is on.
// Built by fighter_aircraft.py, which writes STANDS from LETO.xml.
#include <MSFS/MSFS.h>
#include <MSFS/MSFS_WindowsTypes.h>
#include <SimConnect.h>
#include <math.h>

struct Stand { const char* title; double lat, lon, heading; };
static const Stand STANDS[] = {
#include "fighter_aircraft.inc"
};
static const int COUNT = sizeof(STANDS) / sizeof(STANDS[0]);

// metres. The taxi lines pass 22 m from the stands at one end and 26 m at the other, and the next stand is 20 m to the side
static const double AHEAD = 18.5, ASIDE = 9;
static const double AWAY = 60;                                    // where the user has to be for the aircraft to come back to a stand they used
static const double LOAD = 8000, UNLOAD = 10000;
static const int TRIES = 3, CHECK_EVERY = 10, ANSWER_WITHIN = 20;

enum { DEF_POSITION };
enum { REQ_USER = 1, REQ_CREATE = 100, REQ_REMOVE = 200, REQ_CHECK = 300 };
enum State { ABSENT, ASKED, PRESENT };

struct Aircraft { State state; DWORD object, packet; int tries, since; bool answered, used; };
static Aircraft aircraft[COUNT];
static HANDLE sim = 0;
static int seconds = 0;

static void take_away(int i)
{
	SimConnect_AIRemoveObject(sim, aircraft[i].object, REQ_REMOVE + i);
	aircraft[i].state = ABSENT;
}

static void create(int i)
{
	SIMCONNECT_DATA_INITPOSITION p;
	p.Latitude = STANDS[i].lat;
	p.Longitude = STANDS[i].lon;
	p.Altitude = p.Pitch = p.Bank = 0;
	p.Heading = STANDS[i].heading;
	p.OnGround = 1;
	p.Airspeed = 0;
	SimConnect_AICreateSimulatedObject(sim, STANDS[i].title, p, REQ_CREATE + i);
	SimConnect_GetLastSentPacketID(sim, &aircraft[i].packet);
	aircraft[i].state = ASKED;
	aircraft[i].since = seconds;
}

// left alone they roll as much as 17 m from the stand, with every light on
struct Event { const char* name; DWORD value; };
static const Event PARKED[] = {
	{ "FREEZE_LATITUDE_LONGITUDE_SET", 1 }, { "PARKING_BRAKE_SET", 1 },
	{ "NAV_LIGHTS_SET", 0 }, { "BEACON_LIGHTS_SET", 0 }, { "LANDING_LIGHTS_SET", 0 }, { "TAXI_LIGHTS_SET", 0 }, { "STROBES_SET", 0 },
	{ "PANEL_LIGHTS_SET", 0 }, { "RECOGNITION_LIGHTS_SET", 0 }, { "WING_LIGHTS_SET", 0 }, { "LOGO_LIGHTS_SET", 0 }, { "CABIN_LIGHTS_SET", 0 },
	{ "MASTER_BATTERY_SET", 0 },
};
static const int EVENTS = sizeof(PARKED) / sizeof(PARKED[0]);

static void shut_down(DWORD object)
{
	for (int i = 0; i < EVENTS; i++)
		SimConnect_TransmitClientEvent(sim, object, i, PARKED[i].value, SIMCONNECT_GROUP_PRIORITY_HIGHEST, SIMCONNECT_EVENT_FLAG_GROUPID_IS_PRIORITY);
}

static void every_second(double lat, double lon)
{
	seconds++;
	for (int i = 0; i < COUNT; i++)
	{
		const Stand& s = STANDS[i];
		Aircraft& a = aircraft[i];
		double north = (lat - s.lat) * 111050, east = (lon - s.lon) * 111320 * cos(s.lat * M_PI / 180);
		double h = s.heading * M_PI / 180, distance = sqrt(north * north + east * east);
		bool on_stand = fabs(north * cos(h) + east * sin(h)) < AHEAD && fabs(east * cos(h) - north * sin(h)) < ASIDE;

		if (on_stand) a.used = true;
		else if (distance > AWAY) a.used = false;
		if (distance > UNLOAD) a.tries = 0;
		if (a.state == PRESENT)
		{
			if (on_stand || distance > UNLOAD) take_away(i);
			else if (seconds - a.since >= CHECK_EVERY)
			{
				// a new flight can delete the aircraft without telling
				if (!a.answered) take_away(i);
				else
				{
					a.answered = false;
					a.since = seconds;
					shut_down(a.object);
					SimConnect_RequestDataOnSimObject(sim, REQ_CHECK + i, DEF_POSITION, a.object, SIMCONNECT_PERIOD_ONCE);
				}
			}
		}
		else if (a.state == ASKED)
		{
			if (seconds - a.since > ANSWER_WITHIN) { a.state = ABSENT; a.tries++; }
		}
		else if (!a.used && distance < LOAD && a.tries < TRIES) create(i);
	}
}

static void CALLBACK dispatch(SIMCONNECT_RECV* message, DWORD, void*)
{
	switch (message->dwID)
	{
	case SIMCONNECT_RECV_ID_ASSIGNED_OBJECT_ID:
	{
		SIMCONNECT_RECV_ASSIGNED_OBJECT_ID* m = (SIMCONNECT_RECV_ASSIGNED_OBJECT_ID*)message;
		int i = (int)m->dwRequestID - REQ_CREATE;
		if (i < 0 || i >= COUNT) break;
		if (aircraft[i].state != ASKED) { SimConnect_AIRemoveObject(sim, m->dwObjectID, REQ_REMOVE + i); break; }
		aircraft[i].object = m->dwObjectID;
		aircraft[i].state = PRESENT;
		aircraft[i].since = seconds;
		aircraft[i].answered = true;
		aircraft[i].tries = 0;
		shut_down(m->dwObjectID);
		break;
	}
	case SIMCONNECT_RECV_ID_EXCEPTION:
	{
		SIMCONNECT_RECV_EXCEPTION* m = (SIMCONNECT_RECV_EXCEPTION*)message;
		for (int i = 0; i < COUNT; i++)
			if (aircraft[i].state == ASKED && aircraft[i].packet == m->dwSendID) { aircraft[i].state = ABSENT; aircraft[i].tries++; }
		break;
	}
	case SIMCONNECT_RECV_ID_SIMOBJECT_DATA:
	{
		SIMCONNECT_RECV_SIMOBJECT_DATA* m = (SIMCONNECT_RECV_SIMOBJECT_DATA*)message;
		const double* position = (const double*)&m->dwData;
		int i = (int)m->dwRequestID - REQ_CHECK;
		if (m->dwRequestID == REQ_USER) every_second(position[0], position[1]);
		else if (i >= 0 && i < COUNT) aircraft[i].answered = true;
		break;
	}
	}
}

extern "C" MSFS_CALLBACK void module_init(void)
{
	if (FAILED(SimConnect_Open(&sim, "LETO fighters", 0, 0, 0, 0))) { sim = 0; return; }
	SimConnect_AddToDataDefinition(sim, DEF_POSITION, "PLANE LATITUDE", "degrees");
	SimConnect_AddToDataDefinition(sim, DEF_POSITION, "PLANE LONGITUDE", "degrees");
	for (int i = 0; i < EVENTS; i++) SimConnect_MapClientEventToSimEvent(sim, i, PARKED[i].name);
	SimConnect_RequestDataOnSimObject(sim, REQ_USER, DEF_POSITION, SIMCONNECT_OBJECT_ID_USER, SIMCONNECT_PERIOD_SECOND);
	SimConnect_CallDispatch(sim, dispatch, 0);
}

extern "C" MSFS_CALLBACK void module_deinit(void)
{
	if (!sim) return;
	for (int i = 0; i < COUNT; i++)
		if (aircraft[i].state == PRESENT) take_away(i);
	SimConnect_Close(sim);
}
