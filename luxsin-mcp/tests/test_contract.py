import unittest
from unittest.mock import AsyncMock, patch

from luxsin_mcp import server


class DeviceWrites(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.device = AsyncMock()
        self.state = dict(device='Luxsin-B9', dsp_enable=0, audio_enable=0, virtual_room_enable=0, input=0, bt_status=2)
        self.device.read.return_value = self.state
        self.enterContext(patch.object(server, 'selected_device', self.device))

    async def test_explicit_combination_only(self):
        for params in [dict(virtual_room_enable=1), dict(fir_enable=1), dict(bt_next=1),
                       dict(virtual_room_id=4), dict(peqSelect=1), dict(virtual_room_enable=1, audio_enable=1, dsp_enable=1)]:
            with self.assertRaises(ValueError, msg=str(params)):
                await server.luxsin_api_settings(params)
        self.device.settings.assert_not_awaited()
        params = dict(virtual_room_enable=1, dsp_enable=1)
        await server.luxsin_api_settings(params)
        self.device.settings.assert_awaited_once_with(params)
        self.state.update(params)
        with self.assertRaises(ValueError):
            await server.luxsin_api_settings(dict(audio_enable=1))
        await server.luxsin_api_settings(dict(dsp_enable=0))
        self.device.settings.assert_awaited_with(dict(dsp_enable=0))

    async def test_unknown_dependency_and_unrelated_write(self):
        del self.state['audio_enable']
        with self.assertRaises(ValueError):
            await server.luxsin_api_settings(dict(virtual_room_enable=1, dsp_enable=1))
        self.assertEqual(self.device.read.await_count, 2)
        await server.luxsin_api_settings(dict(balance=-35))
        self.device.settings.assert_awaited_once_with(dict(balance=-35))

    async def test_bh9_bluetooth(self):
        self.state['device'] = 'Luxsin-BH9'
        await server.luxsin_api_settings(dict(bt_play=1))
        self.device.settings.assert_awaited_once_with(dict(bt_play=1))

    async def test_peq_input_only(self):
        self.device.read.return_value = {'peq': [{'filters': '[{"type":10},{"type":11}]'}]}
        data = await server.luxsin_api_peq_list()
        self.assertEqual(data['peq'][0]['filters'], [{'type': 10}, {'type': 11}])
        for code in (8, 10, 11, True):
            with self.assertRaises(ValueError):
                server.Filter(type=code, fc=100, gain=0, q=1)
