//! Validate a user-supplied TOML without launching a second window manager.
use rift_wm::common::config::Config;

fn main() -> anyhow::Result<()> {
    let path = std::env::args_os()
        .nth(1)
        .ok_or_else(|| anyhow::anyhow!("Expected a config path"))?;
    let config = Config::read(std::path::Path::new(&path))?;
    for warning in config.warnings() {
        eprintln!("{warning}");
    }
    let errors = config.validate();
    for issue in &errors {
        eprintln!("{issue}");
    }
    anyhow::ensure!(errors.is_empty(), "Invalid configuration");
    println!("Config OK");
    Ok(())
}
