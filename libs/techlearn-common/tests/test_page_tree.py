from copy import deepcopy

import pytest

from techlearn_common.page_tree import shown_blocks


def block(name: str, *children: dict, **more) -> dict:
    return {"id": name, "type": "paragraph", "children": list(children), **more}


def ids(blocks: list) -> list:
    return [(b["id"], ids(b["children"])) if b["children"] else b["id"] for b in blocks]


def test_a_hidden_block_goes_with_all_that_is_in_it():
    tree = [
        block("a", visible=True),
        block("b", block("c"), visible=False),
        block("d", block("e", visible=False), block("f")),
    ]
    before = deepcopy(tree)
    assert ids(shown_blocks(tree)) == ["a", ("d", ["f"])]
    assert tree == before


@pytest.mark.parametrize(("kind", "key"), [("tabs", "tabs"), ("accordion", "items")])
def test_what_a_removed_tab_or_item_left_behind_is_not_shown(kind, key):
    def shown(slots) -> list:
        both = block("t", block("a"), block("b"), type=kind, props={key: slots})
        return ids(shown_blocks([both]))

    assert shown([{"id": "1", "blockIds": ["b"]}]) == [("t", ["b"])]
    assert shown([{"id": "1", "blockIds": ["b"]}, {"blockIds": ["a", 7, {}]}]) == [
        ("t", ["a", "b"])
    ]
    assert shown([]) == ["t"]
    # Pages from before a slot named its blocks
    assert shown([{"id": "1", "content": "Text"}]) == [("t", ["a", "b"])]
    assert shown(None) == [("t", ["a", "b"])]


def test_a_tree_of_another_shape_is_left_alone():
    assert shown_blocks(None) == []
    assert shown_blocks("x") == []
    odd = [{"type": "tabs", "children": "x"}, {"type": ["tabs"], "children": [1]}, 3]
    assert shown_blocks(odd) == odd
