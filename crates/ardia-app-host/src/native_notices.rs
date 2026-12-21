use gpui_platform::NativeViewNotice;
use serde_json::Value;

pub(crate) fn parse_notice(json: &str) -> Option<NativeViewNotice> {
    let value: Value = serde_json::from_str(json).ok()?;
    let page = value.get("page")?.as_str()?.parse::<u64>().ok()?;
    if page == 0 {
        return None;
    }
    match value.get("event")?.as_str()? {
        "focused" => Some(NativeViewNotice::Focused(page)),
        "gone" => Some(NativeViewNotice::Gone(page)),
        "committed" => value
            .get("seq")?
            .as_str()?
            .parse::<u64>()
            .ok()
            .filter(|seq| *seq != 0)
            .map(|seq| NativeViewNotice::Committed(page, seq)),
        _ => None,
    }
}

pub(crate) fn notice_watch_ended(json: &str) -> bool {
    serde_json::from_str::<Value>(json)
        .ok()
        .is_none_or(|value| value.get("error").is_some())
}
