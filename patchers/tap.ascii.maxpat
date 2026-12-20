{
	"patcher": {
		"fileversion": 1,
		"appversion": {
			"major": 9,
			"minor": 0,
			"revision": 0,
			"architecture": "x64",
			"modernui": 1
		},
		"classnamespace": "box",
		"rect": [
			100.0,
			100.0,
			770.0,
			480.0
		],
		"bglocked": 0,
		"openinpresentation": 0,
		"default_fontsize": 12.0,
		"default_fontface": 0,
		"default_fontname": "Arial",
		"gridonopen": 1,
		"gridsize": [
			15.0,
			15.0
		],
		"gridsnaponopen": 1,
		"objectsnaponopen": 1,
		"statusbarvisible": 2,
		"toolbarvisible": 1,
		"boxanimatetime": 200,
		"description": "Backwards-compatible tap.ascii: text <-> ASCII codes via atoi / itoa",
		"digest": "",
		"tags": "",
		"style": "",
		"boxes": [
			{
				"box": {
					"id": "obj-20",
					"maxclass": "comment",
					"patching_rect": [
						400.0,
						15.0,
						340.0,
						330.0
					],
					"text": "tap.ascii (TapTools backwards compatibility)\n\nConverts between text and ASCII codes. The original external was never published as source; this abstraction does the same with Max's own atoi and itoa, as its reference page said.\n\nMode: @mode atoi (default) or @mode itoa, the argument 1 (itoa) or 0 (atoi), or a \"mode atoi\" / \"mode itoa\" message.\nRight outlet: dumpout (kept for compatibility, unused).\n\nLoad order (2026-12-20): the first message that arrives asks patcherargs for the arguments (onebang), so the mode from the argument applies to it even when a parent's loadbang sends it before this patcher's own load time. What patcherargs sends by itself at load time is not used (gate 1 stays closed), so a mode message sent before it is never overridden by the argument."
				}
			},
			{
				"box": {
					"id": "obj-1",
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
					"comment": "input to convert; mode message"
				}
			},
			{
				"box": {
					"id": "obj-21",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						55.0,
						50.0,
						22.0
					],
					"numinlets": 1,
					"numoutlets": 2,
					"text": "t l b",
					"outlettype": [
						"",
						"bang"
					]
				}
			},
			{
				"box": {
					"id": "obj-2",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						95.0,
						85.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "route mode",
					"outlettype": [
						"",
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-22",
					"maxclass": "newobj",
					"patching_rect": [
						130.0,
						95.0,
						70.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "onebang 1",
					"outlettype": [
						"bang",
						"bang"
					]
				}
			},
			{
				"box": {
					"id": "obj-23",
					"maxclass": "newobj",
					"patching_rect": [
						130.0,
						130.0,
						70.0,
						22.0
					],
					"numinlets": 1,
					"numoutlets": 3,
					"text": "t b b b",
					"outlettype": [
						"bang",
						"bang",
						"bang"
					]
				}
			},
			{
				"box": {
					"id": "obj-25",
					"maxclass": "message",
					"patching_rect": [
						130.0,
						165.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "0",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-3",
					"maxclass": "newobj",
					"patching_rect": [
						180.0,
						165.0,
						75.0,
						22.0
					],
					"numinlets": 1,
					"numoutlets": 2,
					"text": "patcherargs",
					"outlettype": [
						"",
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-24",
					"maxclass": "message",
					"patching_rect": [
						290.0,
						165.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "1",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-5",
					"maxclass": "newobj",
					"patching_rect": [
						230.0,
						200.0,
						85.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "route mode",
					"outlettype": [
						"",
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-26",
					"maxclass": "newobj",
					"patching_rect": [
						130.0,
						235.0,
						45.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "gate 1",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-4",
					"maxclass": "newobj",
					"patching_rect": [
						130.0,
						270.0,
						150.0,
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
					]
				}
			},
			{
				"box": {
					"id": "obj-8",
					"maxclass": "message",
					"patching_rect": [
						130.0,
						305.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "1",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-9",
					"maxclass": "message",
					"patching_rect": [
						170.0,
						305.0,
						30.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"text": "2",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-7",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						340.0,
						60.0,
						22.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"text": "gate 2 1",
					"outlettype": [
						"",
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-10",
					"maxclass": "newobj",
					"patching_rect": [
						20.0,
						375.0,
						40.0,
						22.0
					],
					"numinlets": 3,
					"numoutlets": 1,
					"text": "atoi",
					"outlettype": [
						"list"
					]
				}
			},
			{
				"box": {
					"id": "obj-11",
					"maxclass": "newobj",
					"patching_rect": [
						90.0,
						375.0,
						40.0,
						22.0
					],
					"numinlets": 3,
					"numoutlets": 1,
					"text": "itoa",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"id": "obj-12",
					"maxclass": "outlet",
					"patching_rect": [
						20.0,
						420.0,
						30.0,
						30.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"comment": "converted output"
				}
			},
			{
				"box": {
					"id": "obj-13",
					"maxclass": "outlet",
					"patching_rect": [
						150.0,
						420.0,
						30.0,
						30.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"comment": "dumpout"
				}
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-1",
						0
					],
					"destination": [
						"obj-21",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-21",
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
						"obj-21",
						1
					],
					"destination": [
						"obj-22",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-22",
						0
					],
					"destination": [
						"obj-23",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-23",
						2
					],
					"destination": [
						"obj-24",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-24",
						0
					],
					"destination": [
						"obj-26",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-23",
						1
					],
					"destination": [
						"obj-3",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-23",
						0
					],
					"destination": [
						"obj-25",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-25",
						0
					],
					"destination": [
						"obj-26",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-3",
						0
					],
					"destination": [
						"obj-26",
						1
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-3",
						1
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
						"obj-26",
						1
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-26",
						0
					],
					"destination": [
						"obj-4",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-2",
						0
					],
					"destination": [
						"obj-4",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-2",
						1
					],
					"destination": [
						"obj-7",
						1
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-4",
						0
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
						"obj-4",
						2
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
						"obj-4",
						1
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
						"obj-4",
						3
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
						"obj-7",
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
						"obj-7",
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
						"obj-10",
						0
					]
				}
			},
			{
				"patchline": {
					"source": [
						"obj-7",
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
						"obj-12",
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
						"obj-12",
						0
					]
				}
			}
		]
	}
}
