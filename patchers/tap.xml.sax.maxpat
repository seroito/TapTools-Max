{
	"patcher": {
		"rect": [
			158.0,
			266.0,
			286.0,
			280.0
		],
		"bgcolor": [
			0.1,
			0.1,
			0.1,
			1.0
		],
		"bglocked": 0,
		"defrect": [
			158.0,
			266.0,
			286.0,
			280.0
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
					"maxclass": "newobj",
					"text": "sel done",
					"fontsize": 7.9,
					"numinlets": 1,
					"patching_rect": [
						100.0,
						150.0,
						45.0,
						17.0
					],
					"numoutlets": 2,
					"fontname": "Arial",
					"outlettype": [
						"bang",
						""
					],
					"id": "obj-1"
				}
			},
			{
				"box": {
					"maxclass": "outlet",
					"numinlets": 1,
					"patching_rect": [
						236.0,
						215.0,
						15.0,
						15.0
					],
					"numoutlets": 0,
					"id": "obj-2",
					"comment": "info"
				}
			},
			{
				"box": {
					"maxclass": "outlet",
					"numinlets": 1,
					"patching_rect": [
						181.0,
						215.0,
						15.0,
						15.0
					],
					"numoutlets": 0,
					"id": "obj-3",
					"comment": "CDATA"
				}
			},
			{
				"box": {
					"maxclass": "outlet",
					"numinlets": 1,
					"patching_rect": [
						126.0,
						215.0,
						15.0,
						15.0
					],
					"numoutlets": 0,
					"id": "obj-4",
					"comment": "XML Attributes"
				}
			},
			{
				"box": {
					"maxclass": "outlet",
					"numinlets": 1,
					"patching_rect": [
						71.0,
						215.0,
						15.0,
						15.0
					],
					"numoutlets": 0,
					"id": "obj-5",
					"comment": "Element Names"
				}
			},
			{
				"box": {
					"maxclass": "outlet",
					"numinlets": 1,
					"patching_rect": [
						16.0,
						215.0,
						15.0,
						15.0
					],
					"numoutlets": 0,
					"id": "obj-6",
					"comment": "Element Index Number"
				}
			},
			{
				"box": {
					"maxclass": "inlet",
					"numinlets": 0,
					"patching_rect": [
						16.0,
						15.0,
						15.0,
						15.0
					],
					"numoutlets": 1,
					"outlettype": [
						""
					],
					"id": "obj-7",
					"comment": "commands"
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"text": "patcherargs",
					"fontsize": 7.9,
					"numinlets": 1,
					"patching_rect": [
						100.0,
						110.0,
						63.0,
						17.0
					],
					"numoutlets": 2,
					"fontname": "Arial",
					"outlettype": [
						"",
						""
					],
					"id": "obj-8"
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"text": "mxj tap_xml_sax",
					"fontsize": 7.9,
					"numinlets": 1,
					"patching_rect": [
						16.0,
						175.0,
						233.0,
						17.0
					],
					"numoutlets": 5,
					"fontname": "Arial",
					"outlettype": [
						"",
						"",
						"",
						"",
						""
					],
					"id": "obj-9"
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"id": "obj-10",
					"patching_rect": [
						16.0,
						40.0,
						40.0,
						17.0
					],
					"numinlets": 1,
					"numoutlets": 2,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "t l b",
					"outlettype": [
						"",
						"bang"
					]
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"id": "obj-11",
					"patching_rect": [
						60.0,
						65.0,
						55.0,
						17.0
					],
					"numinlets": 2,
					"numoutlets": 2,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "onebang 1",
					"outlettype": [
						"bang",
						"bang"
					]
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"id": "obj-12",
					"patching_rect": [
						60.0,
						88.0,
						50.0,
						17.0
					],
					"numinlets": 1,
					"numoutlets": 3,
					"fontname": "Arial",
					"fontsize": 7.9,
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
					"maxclass": "message",
					"id": "obj-13",
					"patching_rect": [
						60.0,
						110.0,
						20.0,
						15.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "0",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"maxclass": "message",
					"id": "obj-14",
					"patching_rect": [
						180.0,
						110.0,
						20.0,
						15.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "1",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"maxclass": "newobj",
					"id": "obj-15",
					"patching_rect": [
						100.0,
						130.0,
						40.0,
						17.0
					],
					"numinlets": 2,
					"numoutlets": 1,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "gate 1",
					"outlettype": [
						""
					]
				}
			},
			{
				"box": {
					"maxclass": "comment",
					"textcolor" : [ 0.95, 0.95, 0.95, 1.0 ],
					"id": "obj-16",
					"patching_rect": [
						130.0,
						15.0,
						150.0,
						90.0
					],
					"numinlets": 1,
					"numoutlets": 0,
					"fontname": "Arial",
					"fontsize": 7.9,
					"text": "Load order (2026-12-20): the first message asks patcherargs for the @attributes before it goes on to mxj, so they apply even when a parent sends from its own loadbang first. What patcherargs sends by itself at load time is not used (gate 1 closed)."
				}
			}
		],
		"lines": [
			{
				"patchline": {
					"source": [
						"obj-9",
						4
					],
					"destination": [
						"obj-2",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						3
					],
					"destination": [
						"obj-3",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						2
					],
					"destination": [
						"obj-4",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						1
					],
					"destination": [
						"obj-5",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-9",
						0
					],
					"destination": [
						"obj-6",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-1",
						1
					],
					"destination": [
						"obj-9",
						0
					],
					"hidden": 0,
					"midpoints": [
						98.5,
						89.0,
						25.5,
						89.0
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
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-10",
						0
					],
					"destination": [
						"obj-9",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-10",
						1
					],
					"destination": [
						"obj-11",
						0
					],
					"hidden": 0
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
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-12",
						2
					],
					"destination": [
						"obj-14",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-14",
						0
					],
					"destination": [
						"obj-15",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-12",
						1
					],
					"destination": [
						"obj-8",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-12",
						0
					],
					"destination": [
						"obj-13",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-13",
						0
					],
					"destination": [
						"obj-15",
						0
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-8",
						1
					],
					"destination": [
						"obj-15",
						1
					],
					"hidden": 0
				}
			},
			{
				"patchline": {
					"source": [
						"obj-15",
						0
					],
					"destination": [
						"obj-1",
						0
					],
					"hidden": 0
				}
			}
		]
	}
}
