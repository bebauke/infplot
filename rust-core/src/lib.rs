use eframe::egui;
use egui_plot::{Line, Plot, PlotPoints};
use pyo3::exceptions::{PyRuntimeError, PyValueError};
use pyo3::prelude::*;

struct PlotApp {
    title: String,
    points: Vec<[f64; 2]>,
    x_label: String,
    y_label: String,
}

impl eframe::App for PlotApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        egui::CentralPanel::default().show(ctx, |ui| {
            ui.heading(&self.title);
            ui.label(format!("y: {}", self.y_label));
            let plot_points: PlotPoints<'_> = self.points.clone().into();
            let line = Line::new("series", plot_points);

            Plot::new("infplot-main")
                .x_axis_label(&self.x_label)
                .y_axis_label(&self.y_label)
                .legend(Default::default())
                .show(ui, |plot_ui| {
                    plot_ui.line(line);
                });
        });
    }
}

#[pyfunction]
fn show_line(
    x: Vec<f64>,
    y: Vec<f64>,
    title: Option<String>,
    x_label: Option<String>,
    y_label: Option<String>,
) -> PyResult<()> {
    if x.len() != y.len() {
        return Err(PyValueError::new_err(
            "x and y must have the same length",
        ));
    }
    if x.is_empty() {
        return Err(PyValueError::new_err("x and y must not be empty"));
    }

    let title = title.unwrap_or_else(|| "infplot".to_string());
    let x_label = render_md_latex_label(&x_label.unwrap_or_else(|| "x".to_string()));
    let y_label = render_md_latex_label(&y_label.unwrap_or_else(|| "y".to_string()));
    let points: Vec<[f64; 2]> = x.iter().zip(y.iter()).map(|(xv, yv)| [*xv, *yv]).collect();

    let native_options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default().with_inner_size([960.0, 640.0]),
        ..Default::default()
    };

    let app_title = title.clone();
    eframe::run_native(
        &title,
        native_options,
        Box::new(move |_cc| {
            Ok(Box::new(PlotApp {
                title: app_title.clone(),
                points,
                x_label,
                y_label,
            }))
        }),
    )
    .map_err(|err| PyRuntimeError::new_err(format!("failed to open egui window: {err}")))?;

    Ok(())
}

fn render_md_latex_label(input: &str) -> String {
    let mut cleaned = input
        .replace("**", "")
        .replace("__", "")
        .replace('*', "")
        .replace('`', "");

    while let Some(start) = cleaned.find('$') {
        let rest = &cleaned[start + 1..];
        if let Some(end_rel) = rest.find('$') {
            let end = start + 1 + end_rel;
            let expr = &cleaned[start + 1..end];
            let rendered = render_latex_expr(expr);
            cleaned.replace_range(start..=end, &rendered);
        } else {
            break;
        }
    }

    cleaned
}

fn render_latex_expr(expr: &str) -> String {
    let mut out = expr.to_string();
    let symbols = [
        ("\\alpha", "alpha"),
        ("\\beta", "beta"),
        ("\\gamma", "gamma"),
        ("\\pi", "pi"),
        ("\\theta", "theta"),
        ("\\mu", "mu"),
        ("\\sigma", "sigma"),
        ("\\Delta", "Delta"),
    ];

    for (key, value) in symbols {
        out = out.replace(key, value);
    }

    apply_power_markup(&out)
}

fn apply_power_markup(input: &str) -> String {
    let mut output = String::with_capacity(input.len());
    let mut chars = input.chars().peekable();

    while let Some(ch) = chars.next() {
        if ch == '^' {
            if let Some('{') = chars.peek().copied() {
                chars.next();
                let mut inner = String::new();
                while let Some(c) = chars.next() {
                    if c == '}' {
                        break;
                    }
                    inner.push(c);
                }
                output.push('^');
                output.push_str(&inner);
                continue;
            }
            if let Some(next) = chars.next() {
                output.push('^');
                output.push(next);
                continue;
            }
        }
        output.push(ch);
    }

    output
}

#[pymodule]
fn _core(_py: Python<'_>, module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(show_line, module)?)?;
    Ok(())
}
