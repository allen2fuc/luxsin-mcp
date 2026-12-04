import unittest
from binascii import Error
from urllib.parse import urlencode

from luxsin_common.crypto import decode_form, decode_response, encoded_response


class CryptoTests(unittest.TestCase):
    sync_data = {'language': 2, 'volume': 164, 'input': 0, 'output': 2, 'version': 1060, 'screenLight': 55, 'vu': 17, 'vu_count': 18, 'sleep': 1, 'screenOff': 0, 'buttonLight': 2, 'buttonShort': 1, 'device': 'Luxsin-B9', 'audioFormat': 'PCM   44.1 kHz', 'autoHome': 0, 'knob_breathlight': 0, 'vuSensor': 0, 'hdmimutepolar': 0, 'hdmiType': 0, 'pcm': 2, 'dreMode': 0, 'dacGain': 1, 'dacArc': 0, 'balance': 0, 'xlr': 0, 'soundStep': 1, 'bootSound': 0, 'dsp_enable': 0, 'peqSelect': 0, 'peqEnable': 0, 'effect_enable': 0, 'effect_value': 0, 'width_enable': 0, 'width_value': 25, 'scene_enable': 0, 'scene_value': 0, 'crossfeed_enable': 0, 'crossfeed_value': 0, 'crossfeed_custom_fc': 700, 'crossfeed_custom_gain': 60, 'subwoofer_enable': 0, 'subwoofer_value': 70, 'subwoofer_rate': 1, 'subwoofer_mix_type': 0, 'subwoofer_gain': 0, 'subwoofer_lpf_enable': 0, 'subwoofer_hpf_enable': 0, 'audio_enable': 0, 'analogGain': 0, 'analog_input': 1, 'analog_bypass': 0, 'subwoofer_delay_main': 0, 'subwoofer_delay': 0, 'subwoofer_delay_main_r': 0, 'subwoofer_delay_r': 0, 'color_enable': 0, 'color_bass_gain': 0, 'color_mid_gain': 0, 'color_treble_gain': 0, 'dacVolumeDirect': 0, 'dacImpedance': 0, 'hpMaxVolume': 0, 'hpStartupVolume': 0, 'hpAmpMode': 0, 'loudness_bass_gain': 70, 'loudness_treble_gain': 70, 'loudness_threshold_gain': -15, 'loudness_enable': 0, 'hearing_enable': 0, 'hearing_select': 0, 'hearing_data': '', 'led_enable': 1, 'led_red': 120, 'led_green': 120, 'led_blue': 120, 'uac_ver': 0, 'fir_enable': 0, 'fir_id': 0, 'os_ratio': 0, 'bt_status': 0, 'mac': '28:2D:06:2F:9B:F8', 'msgCount': 343}
    sync_data_decoded = "nEVbjI2wmIRwkHU8Yrirmv6bmI4uUsxDZsCbUvuglTf3UsxiXMVhmJGimJCrAsUbUwkulwZyO51rAsQiZsKbUwZslvfuOtDyk5q3Usx4ZHirmwerAsQ0XMV5mf6sO0fgmMU8YdpbUwZbkIfiUsxDXMVFj0VukI2BkvjrAsKbUvV4mTGhOtDyk5q3UsxEXMVrmJG3O52dNS6EmMU8YHirkSf5NIZuUsxrdTf1l5ugXeU2UrirjJftNI6SO0VcjJCrArVCC33pUMK3ZM1DUScUnrUbUvR4mS6UO54uUsxiXMVaOv6rJ5VEkIR3NSDyk5q3UsxiXMV5mfZuOwZhlrU8YMirNSGcNI44mSfiO5DqlrU8YMirNSGcNfG2lSerAsKbUwLsOHU8YrirkTVudI6tkHU8YMirkSRsG5RyOrU8YHirkSRsCJVsUsxiXMVrjIDqOvZuUsxiXMV1OTUrAsKbUwZhmI2te0GulMU8YHirjv6hmRZhmI2tUsxiXMVtl0LokI2qjvDuUsxiXMVikJRdkIDuj0CrAsKbUwLulefgjIVbkHU8YMirkIkvkIZ3J5fgjIVbkHU8YMirkIkvkIZ3J0kqOTfuUsxiXMV0NIG3NR6uOvRrOSerAsKbUwmykTGxJ0kqOTfuUsxEZHirl5ZuOvfokI2qjvDuUsxiXMVFj5fgkf65jID4kHU8YMirj0Vhl0ZvkIftJ5fgjIVbkHU8YMirj0Vhl0ZvkIftJ0kqOTfuUsxiXMVslv6Fl5kukIGoj0fFmS6cJ5ksUsx0YPKbUvZEO0ZFkvfukR6smJZ3O54ok5RyOrU8ZsKbUwZ4jwmhO5kulu6uOvRrOSerAsKbUwZ4jwmhO5kulu65jID4kHU8ZFKbUwZ4jwmhO5kulu6EjJGuUsxDXMVFmIV0O56vkJVoOIu1J0G2lSerAsKbUwZ4jwmhO5kulu6wjIugUsxiXMVFmIV0O56vkJVoOTLvJ5fgjIVbkHU8YMirl0frm56hkvfEJ5qiku6uOvRrOSerAsKbUvR4kSuhJ5fgjIVbkHU8YMirjI2qOS6wG5RyOrU8YMirjI2qOS6wJ5uglTf3UsxDXMVqOvRbO5mojwuijJZFUsxiXMVFmIV0O56vkJVokSfbjJuoOIRyOrU8YMirl0frm56hkvfEJ5GuOSR2UsxiXMVFmIV0O56vkJVokSfbjJuoOIRyOu6EUsxiXMVFmIV0O56vkJVokSfbjJuolrU8YMirj56bO0VokI2qjvDuUsxiXMVsO5Dhlu6rjJZFJ5mqNI1rAsKbUvZhOS6EJ54ykR6wjIugUsxiXMVsO5Dhlu63lvfrOSfok5RyOrU8YMirkSRsfv6bmI4uGSuEkIZ3UsxiXMVtjIZVOJLukSRgj5erAsKbUvqidIR1fv6bmI4uUsxiXMVxlRZ3jJV3mJLIO5D4OIerAsKbUvqiCI4idI6tkHU8YMirOS64kS2ul0ZojvRFl46wjIugUsx0YMirOS64kS2ul0ZomTVujvDuJ5mqNI1rAsliXMVbO0ftOvfFl463NTVul5qhOSGok5RyOrU8XdQ4XMVbO0ftOvfFl46uOvRrOSerAsKbUvqujJVyOvmokI2qjvDuUsxiXMVxkIRENI2wJ0ZuOSfsmMU8YMirNSfqlvugk46tjJGqUsxrUrirOSftJ5fgjIVbkHU8YHirOSftJ0VukMU8YdUiXMVbkIGok0VukI1rAsQEYMirOSftJ5VbmIerAsQEYMirmIRsJ0kulrU8YMirkvuEJ5fgjIVbkHU8YMirkvuEJ5utUsxiXMVhl46EjJGyOEU8YMirjwGol0GqmTfFUsxiXMVcjIYrArUEAPxEGPxiZsxEGsx2CsySAMUbUv4Fk3ZhmI23UsxFZPZ6"

    sync_peq = {"peqSelect": 0, "peqEnable": 1, "peq": [], "msgCount": 122}
    sync_peq_expected_encoding = (
        "nEVikJRdkIDuj0CrAsKbUwLulefgjIVbkHU8YHirlSfDUsyOJHirOJZwC564OwCrAsQEYw3="
    )
    sync_peq_decoded = "nEVikJRdkIDuj0CrAsKbUwLulefgjIVbkHU8YMirlSfDUsyOJHirOJZwC564OwCrAsY1Y03=" 
    sync_peq_expected_payload = {"peqSelect": 0, "peqEnable": 0, "peq": [], "msgCount": 383}

    def test_decode_response_matches_sync_data(self):
        self.assertEqual(decode_response(self.sync_data_decoded), self.sync_data)

    def test_decode_response_matches_sync_peq(self):
        self.assertEqual(decode_response(self.sync_peq_decoded), self.sync_peq_expected_payload)

    def test_encoded_response_matches_sync_data(self):
        self.assertEqual(encoded_response(self.sync_data), self.sync_data_decoded)

    def test_encoded_response_matches_sync_peq(self):
        self.assertEqual(encoded_response(self.sync_peq), self.sync_peq_expected_encoding)

    def test_decode_form_accepts_whitespace_and_missing_padding(self):
        encoded = self.sync_peq_decoded.rstrip("=")
        encoded = f"{encoded[:12]} \n{encoded[12:]}"
        body = urlencode({"json": encoded}).encode("ascii")

        self.assertEqual(decode_form(body), self.sync_peq_expected_payload)

    def test_decode_form_requires_exactly_one_json_field(self):
        for body in (b"other=value", b"json=first&json=second"):
            with self.subTest(body=body):
                with self.assertRaisesRegex(ValueError, "Expected one URL-encoded json field"):
                    decode_form(body)

    def test_decode_form_rejects_invalid_base64(self):
        with self.assertRaises(Error):
            decode_form(b"json=%21%21%21%21")

    def test_decode_form_rejects_non_finite_numbers(self):
        for number in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(number=number):
                body = urlencode({"json": encoded_response({"gain": number})}).encode("ascii")
                with self.assertRaisesRegex(ValueError, "Non-finite number"):
                    decode_form(body)
