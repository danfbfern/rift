//! Physical keyboard mappings are scoped to one HID service at a time.
//! Never fall back to a global mapping when a requested device is unavailable.
use crate::common::config::KeyRemap;
use std::collections::BTreeMap;
use std::ptr::NonNull;
use std::sync::mpsc;
use std::thread;
use std::time::Duration;

use objc2_core_foundation::{
    CFArray, CFBoolean, CFDictionary, CFNumber, CFRetained, CFString, CFType,
};

#[link(name = "IOKit", kind = "framework")]
unsafe extern "C" {
    fn IOHIDEventSystemClientCreateSimpleClient(allocator: *const CFType) -> *mut CFType;
    fn IOHIDEventSystemClientCopyServices(client: &CFType) -> *mut CFArray<CFType>;
    fn IOHIDServiceClientCopyProperty(service: &CFType, key: &CFString) -> *mut CFType;
    fn IOHIDServiceClientSetProperty(service: &CFType, key: &CFString, value: &CFType) -> u8;
    fn IOHIDServiceClientGetRegistryID(service: &CFType) -> *const CFType;
}

const MAPPING: &str = "UserKeyMapping";
const SRC: &str = "HIDKeyboardModifierMappingSrc";
const DST: &str = "HIDKeyboardModifierMappingDst";
type Map = BTreeMap<i64, i64>;

fn services() -> Option<(CFRetained<CFType>, CFRetained<CFArray<CFType>>)> {
    // The Create/Copy calls both return retained CoreFoundation objects.
    unsafe {
        let client = CFRetained::from_raw(NonNull::new(IOHIDEventSystemClientCreateSimpleClient(
            std::ptr::null(),
        ))?);
        let list = CFRetained::from_raw(NonNull::new(IOHIDEventSystemClientCopyServices(&client))?);
        Some((client, list))
    }
}

fn property(service: &CFType, name: &str) -> Option<CFRetained<CFType>> {
    unsafe {
        let ptr = IOHIDServiceClientCopyProperty(service, &CFString::from_str(name));
        Some(CFRetained::from_raw(NonNull::new(ptr)?))
    }
}

fn number(value: CFRetained<CFType>) -> Option<i64> {
    value.downcast::<CFNumber>().ok()?.as_i64()
}

fn keyboard(service: &CFType) -> Option<(i64, bool, String)> {
    if number(property(service, "PrimaryUsagePage")?)? != 1
        || number(property(service, "PrimaryUsage")?)? != 6
    {
        return None;
    }
    let builtin = property(service, "Built-In").is_some_and(|v| match v.downcast::<CFBoolean>() {
        Ok(b) => b.as_bool(),
        Err(v) => number(v) == Some(1),
    });
    let product = property(service, "Product")?.downcast::<CFString>().ok()?.to_string();
    // The registry ID is borrowed from the service.
    let id = unsafe { IOHIDServiceClientGetRegistryID(service).as_ref()? };
    Some((id.downcast_ref::<CFNumber>()?.as_i64()?, builtin, product))
}

fn read(service: &CFType) -> Option<Map> {
    let Some(value) = property(service, MAPPING) else {
        return Some(Map::new());
    };
    let array = value.downcast::<CFArray>().ok()?;
    // HID properties are CF objects. Check each element before reading the pair.
    let array = unsafe { CFRetained::cast_unchecked::<CFArray<CFType>>(array) };
    let mut result = Map::new();
    for entry in array.iter() {
        let dict = entry.downcast::<CFDictionary>().ok()?;
        let dict = unsafe { CFRetained::cast_unchecked::<CFDictionary<CFString, CFType>>(dict) };
        let src = number(dict.get(&CFString::from_str(SRC))?)?;
        let dst = number(dict.get(&CFString::from_str(DST))?)?;
        if result.insert(src, dst).is_some() {
            return None;
        }
    }
    Some(result)
}

fn write(service: &CFType, map: &Map) -> bool {
    let src = CFString::from_str(SRC);
    let dst = CFString::from_str(DST);
    let pairs: Vec<_> = map
        .iter()
        .map(|(&from, &to)| {
            CFDictionary::<CFString, CFNumber>::from_slices(
                &[&src, &dst],
                &[&CFNumber::new_i64(from), &CFNumber::new_i64(to)],
            )
        })
        .collect();
    let array = CFArray::from_retained_objects(&pairs);
    unsafe { IOHIDServiceClientSetProperty(service, &CFString::from_str(MAPPING), &array) != 0 }
}

fn usage(name: &str) -> Result<i64, String> {
    let name = name.to_ascii_lowercase();
    let code = match name.as_str() {
        "capslock" => 0x39,
        "escape" | "esc" => 0x29,
        "tab" => 0x2b,
        "space" => 0x2c,
        "enter" => 0x28,
        "backspace" => 0x2a,
        "leftctrl" => 0xe0,
        "leftshift" => 0xe1,
        "leftalt" => 0xe2,
        "leftcmd" => 0xe3,
        "rightctrl" => 0xe4,
        "rightshift" => 0xe5,
        "rightalt" => 0xe6,
        "rightcmd" => 0xe7,
        _ => match name.strip_prefix('f').and_then(|n| n.parse::<i64>().ok()) {
            Some(n @ 1..=12) => 0x39 + n,
            Some(n @ 13..=20) => 0x68 + n - 13,
            _ => return Err(format!("keyboard.remaps: unsupported key {name}")),
        },
    };
    Ok(0x700000000 | code)
}

pub(crate) fn validate(rules: &[KeyRemap]) -> Result<(), String> {
    let mut keys = std::collections::BTreeSet::new();
    for rule in rules {
        let from = usage(&rule.from)?;
        if rule.device.trim().is_empty()
            || from == usage(&rule.to)?
            || !keys.insert((&rule.device, from))
        {
            return Err(format!(
                "keyboard.remaps: invalid or duplicate mapping for {}",
                rule.from
            ));
        }
    }
    Ok(())
}

fn desired(rules: &[KeyRemap], builtin: bool, product: &str) -> Option<Map> {
    let mut map = Map::new();
    for r in rules {
        let matches = match r.device.as_str() {
            "built_in" => builtin,
            name => name == product,
        };
        if matches && map.insert(usage(&r.from).ok()?, usage(&r.to).ok()?).is_some() {
            return None;
        }
    }
    Some(map)
}

// Only remove pairs this process actually installed. Never replace a mapping
// that another tool created or changed while Rift was running.
fn plan(current: &Map, owned: &Map, requested: &Map) -> (Map, Map) {
    let mut next = current.clone();
    for (from, to) in owned {
        if next.get(from) == Some(to) {
            next.remove(from);
        }
    }
    let mut installed = Map::new();
    for (&from, &to) in requested {
        if let std::collections::btree_map::Entry::Vacant(slot) = next.entry(from) {
            slot.insert(to);
            installed.insert(from, to);
        }
    }
    (next, installed)
}

fn reconcile(rules: &[KeyRemap], owned: &mut BTreeMap<i64, Map>) {
    let Some((_client, list)) = services() else { return };
    for service in list.iter() {
        let Some((id, builtin, product)) = keyboard(&service) else {
            continue;
        };
        let Some(requested) = desired(rules, builtin, &product) else {
            continue;
        };
        if requested.is_empty() && !owned.contains_key(&id) {
            continue;
        }
        let Some(current) = read(&service) else { continue };
        let empty = Map::new();
        let (next, installed) = plan(&current, owned.get(&id).unwrap_or(&empty), &requested);
        if current != next {
            if read(&service).as_ref() != Some(&current) || !write(&service, &next) {
                tracing::warn!("Could not update keyboard mapping for {product}");
                continue;
            }
            if read(&service).as_ref() != Some(&next) {
                tracing::warn!("Keyboard mapping verification failed for {product}");
            }
        }
        if installed.is_empty() {
            owned.remove(&id);
        } else {
            owned.insert(id, installed);
        }
    }
}

#[derive(Default)]
pub(crate) struct Remapper {
    worker: Option<(mpsc::Sender<Vec<KeyRemap>>, thread::JoinHandle<()>)>,
}

impl Remapper {
    pub(crate) fn refresh(&mut self, rules: &[KeyRemap]) {
        if rules.is_empty() {
            self.stop();
            return;
        }
        if validate(rules).is_err() {
            return;
        }
        let (tx, _) = self.worker.get_or_insert_with(|| {
            let (tx, rx) = mpsc::channel::<Vec<KeyRemap>>();
            let worker = thread::spawn(move || {
                let mut owned = BTreeMap::new();
                let mut request = rx.recv().ok();
                while let Some(rules) = request.take() {
                    reconcile(&rules, &mut owned);
                    // The internal HID service can reset shortly after wake.
                    // New config or shutdown interrupts the retry schedule.
                    for ms in [250, 1000, 3000] {
                        match rx.recv_timeout(Duration::from_millis(ms)) {
                            Ok(next) => {
                                request = Some(next);
                                break;
                            }
                            Err(mpsc::RecvTimeoutError::Disconnected) => break,
                            Err(mpsc::RecvTimeoutError::Timeout) => reconcile(&rules, &mut owned),
                        }
                    }
                    if request.is_none() {
                        request = rx.recv().ok();
                    }
                }
                reconcile(&[], &mut owned);
            });
            (tx, worker)
        });
        let _ = tx.send(rules.to_vec());
    }

    pub(crate) fn stop(&mut self) {
        if let Some((tx, worker)) = self.worker.take() {
            drop(tx);
            let _ = worker.join();
        }
    }
}

impl Drop for Remapper {
    fn drop(&mut self) {
        self.stop();
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::common::config::Config;

    #[test]
    fn keyboard_rules_are_scoped_and_validated() {
        let config = Config::parse_validated(
            r#"
            [settings.keyboard]
            modifiers = { F19 = "Ctrl + Alt + Cmd" }
            remaps = [{ device = "built_in", from = "CapsLock", to = "F19" }]
            [keys]
        "#,
        )
        .unwrap();
        let rules = config.settings.keyboard.remaps;
        assert_eq!(
            desired(&rules, true, "Internal"),
            Some(Map::from([(0x700000039, 0x70000006e)]))
        );
        assert_eq!(desired(&rules, false, "External"), Some(Map::new()));
        assert!(validate(&[rules[0].clone(), rules[0].clone()]).is_err());
        assert!(usage("F21").is_err());
        assert!(usage("wrong").is_err());
    }

    #[test]
    fn leave_unrelated_and_preexisting_mappings_untouched() {
        let requested = Map::from([(1, 2)]);
        let other = Map::from([(3, 4)]);
        let (combined, owned) = plan(&other, &Map::new(), &requested);
        assert_eq!(combined, Map::from([(1, 2), (3, 4)]));
        assert_eq!(plan(&combined, &owned, &Map::new()).0, other);
        assert_eq!(plan(&other, &owned, &requested).0, combined);
        assert!(plan(&combined, &Map::new(), &requested).1.is_empty());
        let modified = Map::from([(1, 5)]);
        assert_eq!(plan(&modified, &owned, &requested), (modified, Map::new()));
    }
}
