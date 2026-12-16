"""
Tests that course-author field values are escaped in the student view.
"""
import json
from unittest.mock import Mock

from xblock.runtime import DictKeyValueStore, KvsFieldData
from xblock.test.tools import TestRuntime as Runtime

from invideoquiz import InVideoQuizXBlock


def _render(video_id, timemap, jump_back=''):
    field_data = KvsFieldData(DictKeyValueStore())
    runtime = Runtime(services={'field-data': field_data})
    runtime.local_resource_url = Mock(return_value='/static/resource')
    block = InVideoQuizXBlock(runtime, scope_ids=Mock())
    block.video_id = video_id
    block.timemap = timemap
    block.jump_back = jump_back
    return block.student_view()


def _config_json(content):
    start = content.index('<script type="application/json">')
    start += len('<script type="application/json">')
    end = content.index('</script>', start)
    return json.loads(content[start:end])


def test_video_id_is_escaped_in_html_attribute():
    content = _render('x" onmouseover="alert(1)', '{}').content
    assert 'onmouseover="alert(1)"' not in content
    assert 'data-videoid="x&quot; onmouseover=&quot;alert(1)"' in content


def test_timemap_cannot_close_the_script_element():
    timemap = {'60': '`);alert(1);//</script><script>alert(2)</script>'}
    content = _render('video', json.dumps(timemap)).content
    assert content.count('</script>') == 1
    assert _config_json(content)['timemap'] == timemap


def test_jump_back_cannot_close_the_script_element():
    jump_back = '</script><script>alert(3)</script>'
    content = _render('video', '{}', jump_back).content
    assert content.count('</script>') == 1
    assert _config_json(content)['jumpBack'] == jump_back


def test_no_author_values_are_formatted_into_inline_javascript():
    fragment = _render(
        "x';alert(1);//",
        json.dumps({'60': '${alert(1)}'}),
        "';alert(2);//",
    )
    inline_js = [
        resource for resource in fragment.resources
        if resource.kind == 'text'
        and resource.mimetype == 'application/javascript'
    ]
    assert not inline_js


def test_invalid_timemap_falls_back_to_empty_config():
    content = _render('video', 'not json').content
    assert _config_json(content)['timemap'] == {}


def test_config_keeps_multi_problem_timemap_and_per_problem_jump_back():
    content = _render(
        'video',
        '{"1:30": ["problem-1", "problem-2"]}',
        '{"problem-1": "1:29"}',
    ).content
    assert _config_json(content) == {
        'timemap': {'1:30': ['problem-1', 'problem-2']},
        'jumpBack': {'problem-1': '1:29'},
    }
