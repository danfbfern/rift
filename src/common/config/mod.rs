//! Source documents are editable; runtime configs contain expanded hotkeys.
mod document;
mod parse;
mod schema;
mod types;
pub use document::ConfigDocument;
pub use schema::*;
pub use types::*;
#[cfg(test)]
mod tests;

/// Lab only layers a sibling of config.toml. Other --config files are standalone.
pub(crate) fn lab_overrides(path: &std::path::Path) -> std::io::Result<Option<String>> {
    if path.file_name() != Some(std::ffi::OsStr::new("config.toml")) {
        return Ok(None);
    }
    match std::fs::read_to_string(path.with_file_name("lab.toml")) {
        Ok(text) => Ok(Some(text)),
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(error),
    }
}
