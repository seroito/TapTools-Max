{
	"patcher": {
		"rect": [
			389.0,
			253.0,
			420.0,
			330.0
		],
		"bgcolor": [
			0.1,
			0.1,
			0.1,
			1.0
		],
		"bglocked": 0,
		"defrect": [
			389.0,
			253.0,
			420.0,
			330.0
		],
		"openrect": [
			0.0,
			0.0,
			0.0,
			0.0
		],
		"openinpresentation": 0,
		"default_fontsize": 9.0,
		"default_fontface": 0,
		"default_fontname": "Verdana",
		"gridonopen": 0,
		"gridsize": [
			10.0,
			5.0
		],
		"gridsnaponopen": 0,
		"toolbarvisible": 1,
		"boxanimatetime": 200,
		"imprint": 0,
		"metadata": [],
		"boxes": [
			{
				"box": {
					"id": "obj-3",
					"maxclass": "inlet",
					"patching_rect": [
						20.0,
						15.0,
						30.0,
						30.0
					],
					"numinlets": 0,
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"comment": "",
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-5",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						55.0,
						80.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "route mode",
					"outlettype": [
						"",
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-6",
					"maxclass": "newobj",
					"patching_rect": [
						110.0,
						90.0,
						140.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 5,
					"text": "route 0 1 atoi itoa",
					"outlettype": [
						"",
						"",
						"",
						"",
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-7",
					"maxclass": "message",
					"patching_rect": [
						110.0,
						125.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "1",
					"outlettype": [
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-8",
					"maxclass": "message",
					"patching_rect": [
						150.0,
						125.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "2",
					"outlettype": [
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-9",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						160.0,
						60.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "gate 2 1",
					"outlettype": [
						"",
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-10",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						195.0,
						40.0,
						22.0
					],
					"numinlets": 3,
					"numoutlets": 1,
					"text": "atoi",
					"outlettype": [
						"list"
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-11",
					"maxclass": "newobj",
					"patching_rect": [
						80.0,
						195.0,
						40.0,
						22.0
					],
					"numinlets": 3,
					"numoutlets": 1,
					"text": "itoa",
					"outlettype": [
						""
					],
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-2",
					"maxclass": "outlet",
					"patching_rect": [
						20.0,
						240.0,
						30.0,
						30.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"comment": "",
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-12",
					"maxclass": "comment",
					"textcolor" : [ 0.95, 0.95, 0.95, 1.0 ],
					"patching_rect": [
						190.0,
						15.0,
						220.0,
						200.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"text": "tap.atoi (TapTools backwards compatibility, 2014 abstraction)\n\nWas [tap.ascii]; since 2026-12-20 the mode is the gate's initial state (gate 2 1), set when this box is created, so data from a parent's loadbang is already converted right. A \"mode atoi\" / \"mode itoa\" message still switches it, as before.\nRight outlet: dumpout of the old tap.ascii, unused.",
					"fontname": "Arial",
					"fontsize": 9.0
				}
			},
			{
				"box": {
					"id": "obj-1",
					"maxclass": "outlet",
					"patching_rect": [
						150.0,
						240.0,
						30.0,
						30.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"comment": "",
					"fontname": "Arial"
				}
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-3",
						0
					],
					"destination": [
						"obj-5",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-5",
						0
					],
					"destination": [
						"obj-6",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-5",
						1
					],
					"destination": [
						"obj-9",
						1
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-6",
						0
					],
					"destination": [
						"obj-7",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-6",
						2
					],
					"destination": [
						"obj-7",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-6",
						1
					],
					"destination": [
						"obj-8",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-6",
						3
					],
					"destination": [
						"obj-8",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-7",
						0
					],
					"destination": [
						"obj-9",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-8",
						0
					],
					"destination": [
						"obj-9",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						0
					],
					"destination": [
						"obj-10",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						1
					],
					"destination": [
						"obj-11",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-10",
						0
					],
					"destination": [
						"obj-2",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-11",
						0
					],
					"destination": [
						"obj-2",
						0
					]
				}
			}
		]
	}
}
