# Canonical model check — Gemini generateContent.
# CONTRACT: a reply counts only when its `modelVersion` names the requested model. Google can route
# a retired id to another model (#1235), and that model's verdict is not the one the user asked for.
# Accepted, with or without a leading `models/`: the requested id itself, or that id plus numeric
# groups of two or more digits (`-001`, `-09-2025`), which Google uses for a pinned or dated version
# of the same model. Any other suffix is another model (`gemini-3.1-pro-preview-customtools`). A
# missing or non-string `modelVersion` fails closed, and so does a body with more than one JSON
# value. Used with `jq -e --arg model "$ARS_CROSS_MODEL"`: exit 0 = the requested model answered;
# non-0 = the caller emits CROSS-MODEL-ERROR.
def obj($x): if ($x | type) == "object" then $x else {} end;
# `inputs` goes first: it must read the rest of the body even when the first value does not match.
([inputs] | length == 0)
and (obj(.).modelVersion
  | type == "string"
    and (ltrimstr("models/") | startswith($model) and (ltrimstr($model) | test("\\A(-[0-9]{2,})*\\z"))))
