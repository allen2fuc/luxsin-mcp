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


class ProductSchemas(unittest.IsolatedAsyncioTestCase):
    async def test_all_products_and_sections(self):
        models = {'Luxsin-B9', 'Luxsin-BD9', 'Luxsin-BH9', 'Luxsin-X8', 'Luxsin-X9'}
        self.assertEqual(set(server.ENUMS['models']), models)
        for model in models:
            with self.subTest(model=model):
                data = await server.luxsin_api_schema(model, 'syncData')
                peq = await server.luxsin_api_schema(model, 'syncPeq')
                self.assertIn('volume', data['schema']['properties'])
                self.assertIn('input', data['enums'])
                self.assertIn('peq', peq['schema']['properties'])
                if model in ('Luxsin-B9', 'Luxsin-BD9'):
                    self.assertIn('virtual_room_enable', data['enums'])
                    self.assertIn('fir_enable', data['schema']['properties'])


class VirtualRoom(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.device = AsyncMock()
        self.enterContext(patch.object(server, 'selected_device', self.device))
        self.state = dict(device='Luxsin-BD9', dsp_enable=1, audio_enable=0, virtual_room_enable=1)
        self.device.read.return_value = self.state

    async def test_bd9_status(self):
        for dsp, room, expected in [(1, 1, 'active'), (0, 1, 'bypassed'), (1, 0, 'disabled')]:
            self.device.read.return_value = dict(self.state, dsp_enable=dsp, virtual_room_enable=room)
            self.assertEqual((await server.luxsin_api_status()).get('virtual_room_status'), expected)

    async def test_status_retry_and_unsupported_models(self):
        self.device.read.side_effect = [dict(self.state, audio_enable=1), self.state.copy()]
        self.assertEqual((await server.luxsin_api_status()).get('virtual_room_status'), 'active')
        self.assertEqual(self.device.read.await_count, 2)
        for model in ('Luxsin-X8', 'Luxsin-X9', 'Luxsin-BH9', 'unknown'):
            self.device.read.side_effect = [dict(device=model, volume=100)]
            state = await server.luxsin_api_status()
            self.assertNotIn('virtual_room_status', state)
            self.assertEqual(state['volume_db'], -50.0)

    async def test_bd9_conflict_rechecked_and_blocked(self):
        self.state['audio_enable'] = 1
        with self.assertRaisesRegex(ValueError, '冲突'):
            await server.luxsin_api_settings({'dsp_enable': 1})
        self.assertEqual(self.device.read.await_count, 2)
        self.device.settings.assert_not_awaited()

    async def test_missing_room_status_never_assumed_off(self):
        del self.state['virtual_room_enable']
        with self.assertRaisesRegex(ValueError, '虚拟空间.*固件'):
            await server.luxsin_api_settings({'audio_enable': 1})
        self.assertEqual(self.device.read.await_count, 2)
        self.device.settings.assert_not_awaited()
        self.assertEqual((await server.luxsin_api_status()).get('virtual_room_status'), 'unknown')

    async def test_bd9_fir_and_room_switches(self):
        for params in [{'audio_enable': 1}, {'fir_enable': 1}, {'virtual_room_id': 4},
                       {'fir_id': 2}, {'virtual_room_name': 1}]:
            with self.assertRaises(ValueError, msg=str(params)):
                await server.luxsin_api_settings(params)
        self.device.settings.assert_not_awaited()
        for params in [{'virtual_room_enable': 0, 'audio_enable': 1, 'fir_enable': 1},
                       {'virtual_room_enable': 1, 'audio_enable': 0}]:
            await server.luxsin_api_settings(params)
            self.device.settings.assert_awaited_with(params)
            self.state.update(params)


class StdioServer(unittest.IsolatedAsyncioTestCase):
    async def test_installed_entrypoint_serves_bd9_schema(self):
        import asyncio
        import os
        import sys
        from pathlib import Path

        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        command = Path(sys.executable).with_name('luxsin-mcp.exe' if os.name == 'nt' else 'luxsin-mcp')
        async with asyncio.timeout(30), stdio_client(StdioServerParameters(command=str(command))) as streams:
            async with ClientSession(*streams) as client:
                await client.initialize()
                tools = await client.list_tools()
                self.assertIn('luxsin_api_settings', {tool.name for tool in tools.tools})
                result = await client.call_tool('luxsin_api_schema', {'model': 'Luxsin-BD9'})
                self.assertFalse(result.isError)
                self.assertIn('virtual_room_enable', result.structuredContent['schema']['properties'])
