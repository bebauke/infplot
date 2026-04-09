import math

import infplot

project = infplot.init_project("./demo_project", name="Demo")

structure = infplot.default_line_structure(
	title="Sine wave",
	x_label="$t$ [s]",
	y_label="$y=\\sin(t)$",
)
project.commit_structure(structure, message="Initial structure")

x = [i * 0.01 for i in range(1000)]
y = [math.sin(v) for v in x]

project.write_plotdata("run-001", {"x": x, "y": y})

project.render_line(data_name="run-001")

