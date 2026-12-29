from datetime import datetime

import pytest
from pydantic import ValidationError

from tekore._model.serialise import Model, StrEnum, UnknownModelAttributeWarning
from tekore.model import CurrentlyPlayingContext, Device, SimplePlaylistPaging


class E(StrEnum):
    a = "a"
    b = "b"
    c = "c"


class ECaps(StrEnum):
    a = "A"
    b = "B"
    c = "C"


class TestEnumCaseInsensitive:
    def test_all_caps(self):
        assert E["A"] == E.a
        assert E["B"] == E.b
        assert E["C"] == E.c

    def test_all_lowercase(self):
        assert E["a"] is E.a
        assert E["b"] is E.b
        assert E["c"] is E.c

    def test_in_caps(self):
        assert ECaps.a in ECaps
        assert ECaps.b in ECaps
        assert ECaps.c in ECaps

    def test_all_caps_caps_keys(self):
        assert ECaps["A"] == ECaps.a
        assert ECaps["B"] == ECaps.b
        assert ECaps["C"] == ECaps.c

    def test_all_lowercase_caps_keys(self):
        assert ECaps["a"] is ECaps.a
        assert ECaps["b"] is ECaps.b
        assert ECaps["c"] is ECaps.c

    def test_non_destructive_iter(self):
        # Should not change caps when iterating or accessing values in other means
        for e in ECaps:
            assert e.upper() == e

    def test_value_in_caps(self):
        assert E("A") is E.a


class TestEnumUnknownValue:
    @pytest.mark.parametrize("value", ["d", None, 1])
    def test_unknown_value_raises_value_error(self, value):
        with pytest.raises(ValueError, match="is not a valid E"):
            E(value)

    @pytest.mark.parametrize("value", ["d", None])
    def test_unknown_value_in_model_raises_validation_error(self, value):
        class C(Model):
            v: E

        with pytest.raises(ValidationError):
            C(v=value)

    def test_unknown_value_falls_back_to_next_union_member(self):
        class WithEnum(Model):
            v: E

        class WithOptionalStr(Model):
            v: str | None

        class C(Model):
            m: WithEnum | WithOptionalStr

        assert isinstance(C(m={"v": None}).m, WithOptionalStr)


class TestSerialisableEnum:
    def test_enum_repr_shows_enum(self):
        assert "E.a" in repr(E.a)

    def test_enum_str_is_name(self):
        e = StrEnum("e", "a b c")
        assert str(e.a) == "a"

    def test_enum_is_sortable(self):
        enums = list(E)[::-1]
        assert sorted(enums) == enums[::-1]


class TestModel:
    def test_enum_in_model(self):
        class C(Model):
            v: E

        c = C(v=E.a)
        assert isinstance(c.model_dump()["v"], str)
        assert c.model_dump_json() == '{"v":"a"}'

    def test_timestamps_in_model(self):
        class C(Model):
            v: datetime

        C(v="2019-01-01T12:00:00Z")
        C(v="2019-01-01T12:00:00.1234Z")

    def test_unknown_attribute_ignored(self):
        class Data(Model):
            i: int

        with pytest.warns(UnknownModelAttributeWarning):
            data = Data(i=1, u=2)

        with pytest.raises(AttributeError):
            assert data.u
        assert "u" not in data.model_dump_json()


class TestSimplePlaylistPaging:
    def test_null_items_and_empty_playlists_are_none(self):
        empty = {
            "collaborative": False,
            "description": None,
            "external_urls": {"spotify": "https://open.spotify.com/playlist/null"},
            "href": "https://api.spotify.com/v1/playlists/null",
            "id": None,
            "images": [{"height": None, "url": None, "width": None}],
            "name": None,
            "owner": {
                "display_name": None,
                "external_urls": {"spotify": "https://open.spotify.com/user/null"},
                "href": "https://api.spotify.com/v1/users/null",
                "id": None,
                "type": "user",
                "uri": None,
            },
            "primary_color": None,
            "public": True,
            "snapshot_id": None,
            "tracks": {
                "href": "https://api.spotify.com/v1/playlists/null/tracks",
                "total": None,
            },
            "items": {
                "href": "https://api.spotify.com/v1/playlists/null/items",
                "total": None,
            },
            "type": "playlist",
            "uri": None,
        }
        paging = SimplePlaylistPaging(
            href="h",
            items=[None, empty],
            limit=2,
            next=None,
            total=2,
            offset=0,
            previous=None,
        )
        assert paging.items == [None, None]


class TestDevice:
    @staticmethod
    def device(device_id):
        return {
            "id": device_id,
            "is_active": True,
            "is_private_session": False,
            "is_restricted": device_id is None,
            "name": "Speaker",
            "type": "Speaker",
            "volume_percent": 50,
            "supports_volume": True,
        }

    @pytest.mark.parametrize("device_id", ["device-id", None])
    def test_device_id(self, device_id):
        device = Device(**self.device(device_id))
        assert device.id == device_id
        assert device.model_dump()["id"] == device_id

    @pytest.mark.parametrize("device_id", ["device-id", None])
    def test_currently_playing_context_device_id(self, device_id):
        context = CurrentlyPlayingContext(
            actions={"disallows": {}},
            currently_playing_type="track",
            is_playing=True,
            timestamp=1,
            context=None,
            progress_ms=0,
            item=None,
            device=self.device(device_id),
            repeat_state="off",
            shuffle_state=False,
            smart_shuffle=False,
        )
        assert context.device.id == device_id

    def test_invalid_device_id(self):
        with pytest.raises(ValidationError):
            Device(**self.device(["invalid"]))
