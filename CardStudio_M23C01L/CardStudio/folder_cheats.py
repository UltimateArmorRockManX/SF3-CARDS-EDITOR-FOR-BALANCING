"""Action Replay folder-only trial generator for MMSF3 Japanese Rev.01.

The source addresses are verified on owner's Japanese BA/RJ saves in M9;
this creates *text*, not save bytes. It does NOT alter the Card Box inventory.

Action Replay 16-bit write code: 1AAAAAAA 0000VVVV.
94000130 FFFB0000 gates all writes on SELECT being pressed.
"""
from __future__ import annotations

from dataclasses import dataclass

# M9 measured consecutive 30x u16 card lists and 0x52 stride between folders.
# Exact Japanese Rev.01 mapping; NOT US game or other ROM revisions.
FOLDER_BASE = {'CRBJ':0x020F37E6, 'CRRJ':0x020F3806}
FOLDER_STRIDE = 0x52
SLOTS = 30
TRIAL_IDS = set(range(1,407))

@dataclass(frozen=True)
class TrialCode:
    game_code: str
    card_id: int
    count: int
    folder: int
    first_slot: int
    addresses: tuple[int, ...]
    action_replay: str


def generate_trial_code(game_code:str, card_id:int, count:int=1,
                        folder:int=1, first_slot:int=1)->TrialCode:
    """Replace count consecutive folder positions, not the card-box stock.

    Deliberately refuses to go past folder boundaries or overwrite random RAM.
    """
    if game_code not in FOLDER_BASE:
        raise ValueError('Chỉ hỗ trợ Black Ace/Red Joker Nhật Rev.01 đã kiểm chứng')
    if not isinstance(card_id,int) or isinstance(card_id,bool) or card_id not in TRIAL_IDS:
        raise ValueError('Cấp card hiện hỗ trợ ID1–406; ID mới hơn chưa có đường dùng hoàn chỉnh trong game')
    for key,val,low,high in (('Số lượng',count,1,30),('Folder',folder,1,3),('Vị trí bắt đầu',first_slot,1,30)):
        if type(val) is not int or not low<=val<=high:
            raise ValueError(f'{key} phải trong {low}..{high}')
    if count+first_slot-1>SLOTS:
        raise ValueError('Số card vượt quá 30 ô; giảm số lượng hoặc đổi ô bắt đầu')
    start=FOLDER_BASE[game_code]+(folder-1)*FOLDER_STRIDE+(first_slot-1)*2
    addresses=tuple(start+2*i for i in range(count))
    payload=['94000130 FFFB0000']
    payload += [f'1{a & 0x0FFFFFFF:07X} 0000{card_id:04X}' for a in addresses]
    payload.append('D2000000 00000000')
    return TrialCode(game_code,card_id,count,folder,first_slot,addresses,'\n'.join(payload))


def make_instructions(code:TrialCode)->str:
    from card_names import english_name
    variant='Black Ace' if code.game_code=='CRBJ' else 'Red Joker'
    return (f'Bản Nhật Rev.01 {variant} — ID{code.card_id} {english_name(code.card_id)} ×{code.count} '
            f'ghi vào Folder{code.folder} từ ô {code.first_slot}.\n'
            'Đây là thay THẾ các ô Folder, KHÔNG phải cộng vào kho Card Box.\n'
            '1. Sao lưu save .sav, đóng ROM nếu cần cập nhật bản vá; nạp ROM đã chỉnh card ID này.\n'
            '2. melonDS: System → Enable cheats; System → Setup cheat codes → New AR Code.\n'
            '3. Dán code bên dưới, bật code; trong world giữ SELECT rồi vào/thoát menu Folder để refresh.\n'
            '4. Kiểm tra card hiển thị đúng. Tắt cheat ngay sau khi cấp; SAVE từ menu game để giữ Folder.\n'
            '5. Nếu muốn REG, chọn card trong Folder rồi nhấn nút Y của NDS.\n'
            'Không bật đồng thời nhiều cheat ghi cùng vị trí; KHÔNG áp dụng cho bản US.\n\n'
            + code.action_replay + '\n')
