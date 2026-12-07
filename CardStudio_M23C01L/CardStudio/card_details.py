"""Card inspection and damage-only edits, independent of effect authoring."""
from copy import deepcopy
import json
from editor_core import verify_rom, offsets, validate_project, sha
from native_hit_profile import ba_descriptor_template
from native_per_hit import FLAG_FIELDS,GUARD_REMOVAL_FIELDS
from card_names import english_name
from card_types import effective_type,CLASS_LABELS,ELEMENT_LABELS,apply_type_fields,apply_attribute_fields,effective_card_attributes

FLAG_NAMES = ('Tạo nhấp nháy sau hit', 'Xuyên nhấp nháy đang có', 'Gây khựng người',
    'Gỡ chống khựng', 'Gỡ chống tê liệt', 'Gỡ chống đóng băng', 'Gỡ chống bong bóng',
    'Gỡ chống mù / lú', 'Gỡ chống hút / đẩy lùi')
EFFECT_NAMES = {'paralysis':'Tê liệt', 'blind':'Mù', 'confuse':'Lú lẫn',
    'freeze':'Đóng băng', 'bubble':'Bong bóng', 'gravity':'Lực hút',
    'hp_bug':'HP Bug', 'knockback':'Đẩy / kéo'}


def inspect_rom(data):
    """Opening bytes never requires a recognized revision or a matching hash."""
    code=data[12:16].decode('ascii', errors='replace') if len(data)>=16 else '?'
    try:
        verified=verify_rom(data)
        return dict(code=verified, editable=True, message='Nhận diện được bố cục M13 đã xác minh.')
    except Exception as exc:
        return dict(code=code, editable=False,
            message=f'Đã mở file ({len(data):,} byte). Chưa nhận diện được bố cục card; chưa thể ghi card. {exc}',
            sha256=sha(data))


def stage_damage(project, card_ids, damage):
    """Change only base damage; retain names, donors and every per-source override."""
    if type(damage) is not int or not 0<=damage<=65535:
        raise ValueError('Sát thương phải là số nguyên từ 0 đến 65535')
    result=deepcopy(project)
    for card in card_ids:
        result['cards'].setdefault(str(card), {})['damage']=damage
    validate_project(result)
    return result


def effective_metadata(data,card_id,entry):
    """The same donor-before-override order used by the ROM writer."""
    code=verify_rom(data);donor=entry.get('effect_donor',card_id)
    a,b=offsets(code,donor)
    visual=bytearray(data[a:a+16]);effect=data[b:b+8]
    visual[0]=apply_type_fields(visual[0],entry)
    visual[2:4]=apply_attribute_fields(int.from_bytes(visual[2:4],'little'),entry).to_bytes(2,'little')
    power=entry.get('damage',int.from_bytes(visual[8:10],'little'))
    visual[8:10]=power.to_bytes(2,'little')
    return visual,effect,power


def _source_visual_matches(visual,snapshot):
    """Class/color are independent of the native per-hit input descriptor."""
    try:expected=bytearray.fromhex(snapshot.get('visual_without_power_hex',''))
    except (TypeError,ValueError):return False
    if len(expected)!=16:return False
    actual=bytearray(visual)
    for value in (actual,expected):
        value[0]&=0x1c # Preserve the primary element; ignore class/color only.
        value[8:10]=bytes(2)
    return actual==expected


def native_row_usage(data,card_id,entry,library):
    """Return a proven original variant's row plan, or leave every slot open.

    Capacity belongs to the shared backend ABI. It does not establish which
    rows a particular native producer can emit. Changed producers and unknown
    layouts must never inherit an exclusion from the original variant.
    """
    if library is None:return None
    code=verify_rom(data)
    if code not in ('CRBJ','CRRJ'):return None
    if code=='CRRJ':
        from native_rj_module import native_engine_matches
        if not native_engine_matches(data):return None
    from native_source_program import DONORS
    donor=entry.get('effect_donor',card_id)
    if donor not in DONORS:return None
    family,_,capacity=DONORS[donor]
    try:
        contract=library.component('hit.source.'+family).get('contract',{})
        plan=contract.get('native_row_usage_by_donor',{}).get(str(donor))
        if not isinstance(plan,dict) or plan.get('row_capacity')!=capacity:return None
        active=plan.get('active_rows')
        if (not isinstance(active,list) or not active or
                any(type(i) is not int or not 0<=i<capacity for i in active) or
                active!=sorted(set(active))):return None
        _,effect,_=effective_metadata(data,card_id,entry)
        if effect.hex()!=plan.get('effect_hex'):return None
        guards=contract.get('native_row_usage_code_guards',[])
        if not guards:return None
        if code=='CRRJ':
            from native_rj_module import row_usage_guards_match
            if not row_usage_guards_match(data,guards):return None
            return dict(active_rows=list(active),unused_rows=[i for i in range(capacity) if i not in active],
                row_capacity=capacity,scope='equivalent_RJ_variant_with_verified_producer_bytes')
        from native_composite import overlay8
        import hashlib
        base,size,start=overlay8(data)
        for guard in guards:
            address=int(guard['address'],16);length=guard['size'];offset=address-base
            if type(length) is not int or length<=0 or not 0<=offset<=size-length:return None
            if hashlib.sha256(data[start+offset:start+offset+length]).hexdigest()!=guard['sha256']:return None
        return dict(active_rows=list(active),unused_rows=[i for i in range(capacity) if i not in active],
            row_capacity=capacity,scope='original_native_variant_with_verified_producer_bytes')
    except (ValueError,KeyError,TypeError,IndexError):return None


def native_hit_values(data,card_id,entry,library=None,*,source_row=None):
    """Display inherited inputs, without asserting unclassified final hit values.

    Only explicit variant-scoped native status contracts supply numeric defaults.
    Missing knowledge is not zero. Initial descriptor flags are labelled as such.
    """
    visual,effect,power=effective_metadata(data,card_id,entry)
    from hit_elements import ELEMENT_BITS
    primary=(visual[0]>>2)&7
    initial=[] if primary==0 else [list(ELEMENT_BITS)[primary-1]] if 1<=primary<=4 else None
    attrs=effective_card_attributes(data,verify_rom(data),card_id,entry)
    result=dict(power=power,effects={},initial_flags=attrs,source_flags={},initial_elements=initial)
    code=verify_rom(data)
    if code=='CRRJ':
        from native_rj_module import native_engine_matches
        if not native_engine_matches(data):return result
    elif code!='CRBJ':return result
    flags=int.from_bytes(ba_descriptor_template(bytes(visual),effect,card_id)[20:24],'little')
    result['initial_flags']={key:bool(flags&bit) for key,bit in FLAG_FIELDS.items()}
    if library is None:return result
    donor=entry.get('effect_donor',card_id)
    from native_guard_view import SOURCE_SNAPSHOTS,SOURCE_ROW_SNAPSHOTS,SOURCE_LINEAGE_SNAPSHOTS,SOURCE_NATIVE_ID_SNAPSHOTS
    from native_source_program import DONORS
    if donor in DONORS and source_row is not None and (
            type(source_row) is not int or not 0<=source_row<DONORS[donor][2]):
        return result
    usage=native_row_usage(data,card_id,entry,library)
    if usage:
        result['native_row_usage']=usage
        if source_row in usage['unused_rows']:
            result['source_row_usage']='not_used_by_native_variant'
            return result
    rows=SOURCE_LINEAGE_SNAPSHOTS.get(donor,SOURCE_ROW_SNAPSHOTS.get(donor))
    if rows is None:rows=SOURCE_NATIVE_ID_SNAPSHOTS.get(donor)
    if rows is None:
        single=SOURCE_SNAPSHOTS.get(donor)
        rows=[single] if single and DONORS.get(donor,(None,None,0))[2]==1 else []
    if isinstance(rows,dict):
        # Sparse evidence fills only its exact source rows. A card-wide view
        # must not extrapolate sampled rows to unobserved native slots.
        active=usage['active_rows'] if usage else list(range(DONORS[donor][2]))
        captured_rows=([rows[source_row]] if type(source_row) is int and source_row in rows else
            [rows[i] for i in active] if source_row is None and all(i in rows for i in active) else [])
    else:
        captured_rows=rows if source_row is None else [rows[source_row]] if type(source_row) is int and 0<=source_row<len(rows) else []
    if captured_rows and all(
            captured.get('variant')=='BA' and (captured.get('before_native_context_filter') is True
                or captured.get('profile_stage')=='native_profile_after_update_before_authored_override')
            and _source_visual_matches(visual,captured)
            and effect.hex()==captured.get('effect_hex') for captured in captured_rows):
        profiles=[bytes.fromhex(captured['profile_hex']) for captured in captured_rows]
        from hit_elements import ELEMENT_BITS
        element_masks={profile[2] for profile in profiles}
        if 'element' not in entry and len(element_masks)==1:
            result['source_elements']=[key for key,bit in ELEMENT_BITS.items() if profiles[0][2]&bit]
        for name,mask in FLAG_FIELDS.items():
            if name in entry.get('card_attributes',{}):continue
            values={int.from_bytes(profile[8:12],'little')&mask for profile in profiles}
            if len(values)!=1:
                result.setdefault('mixed_source_flags',[]).append(name)
                continue # A card-wide report must not borrow the first hit.
            active=values.pop()
            result['source_flags'][name]=bool(active) if active in (0,mask) else 'Một phần'
        from native_per_hit import EFFECT_FIELDS,decode_effect_request
        for name,(slot,field,limit) in EFFECT_FIELDS.items():
            values={int.from_bytes(profile[16+slot*2:18+slot*2],'little') for profile in profiles}
            if len(values)!=1:
                result.setdefault('mixed_source_effects',[]).append(name)
                continue
            value=decode_effect_request(name,values.pop())
            if value is not None:result['effects'][name]={field:value}
        fixed_powers={captured.get('fixed_power') for captured in captured_rows}
        if len(fixed_powers)==1 and type(next(iter(fixed_powers))) is int:
            result['power']=fixed_powers.pop();result['power_input_kind']='native_fixed_source'
        stages={captured.get('profile_stage','raw_native_input_before_context') for captured in captured_rows}
        result['source_profile_scope']=('captured_native_input_before_context' if stages=={'raw_native_input_before_context'}
            else 'captured_native_profile_after_update_before_authored_override')
        observed=sorted({context for captured in captured_rows for context in captured.get('observed_contexts',[])})
        if observed:result['source_observation_contexts']=observed
        # A sampled trigger is not an unconditional native default. Keep
        # classified conditional inputs visible without pinning that sample.
        for captured in captured_rows:
            for field in ('flags','effects'):
                conditional=captured.get('conditional_source_'+field,{})
                if conditional:
                    result.setdefault('conditional_source_'+field,{}).update(conditional)
                    for name in conditional:result['source_flags' if field=='flags' else 'effects'].pop(name,None)
            for field in ('elements','power'):
                conditional=captured.get('conditional_source_'+field)
                if conditional:
                    result['conditional_source_'+field]=conditional
                    result.pop('source_elements' if field=='elements' else 'power',None)
                    if field=='power':result['power_input_kind']='native_conditional_source'
    def contract(key):
        try:return library.component(key).get('contract',{})
        except (ValueError,KeyError):return {}
    def set_effect(name,value):
        if type(value) is int:result['effects'][name]={'duration_ticks':value}
    terrain=contract('effect.hit.terrain').get('native_by_donor',{}).get(str(donor))
    if terrain is not None:result['terrain']=deepcopy(terrain)
    elif donor in contract('effect.hit.terrain').get('shared_donor_ids',[]):
        from native_terrain_source import FULL
        result['terrain']=dict(kind=None,cells=deepcopy(FULL),explicit_kind_required=True,shared_creation=True,
            description='Có thể thêm tạo ô riêng cho từng hit. Hiệu ứng ô gốc chưa được phân loại; xem hoặc dùng theo game sẽ giữ nguyên.')
    variants=contract('hit.source.cannon').get('variants',{})
    set_effect('paralysis',variants.get(str(donor),{}).get('native_paralysis'))
    cohort=contract('object.source.cannon_parameter_context')
    for name,key in [('paralysis','native_paralysis_ticks'),('confuse','native_confuse_ticks'),('blind','native_black_ink_blind_ticks')]:
        set_effect(name,cohort.get(key,{}).get(str(donor)))
    for component,key,name in [('hit.source.bubble_hook','native_bubble_default','bubble'),
            ('hit.source.mummy_hand','native_default_paralysis','paralysis'),
            ('hit.source.dummy_spider','native_confuse_request','confuse')]:
        spec=contract(component)
        if donor in spec.get('donor_ids',[]):set_effect(name,spec.get(key))
    club=contract('hit.source.club_strong')
    if donor in club.get('donor_ids',[]):set_effect('confuse',club.get('native_confuse_ticks'))
    if donor==239:set_effect('paralysis',contract('object.source.slash_element_break_context').get('native239_paralysis_ticks'))
    # Optional reviewed input shared by this family's rows. Metadata changes
    # outside power invalidate the snapshot, rather than inventing new defaults.
    family=DONORS.get(donor,(None,))[0]
    corvus=contract('hit.source.corvus_raven')
    if family=='corvus_raven' and donor in corvus.get('donor_ids',[]):
        set_effect('gravity',corvus.get('native_gravity_ticks'))
    family_contract=contract('hit.source.'+family) if family else {}
    fixed=family_contract.get('fixed_native_input_power_by_row',{}).get(str(source_row)) if type(source_row) is int else None
    if type(source_row) is int:
        if source_row in family_contract.get('row_roles',{}).get('gravity_emissions',[]):
            fixed=family_contract.get('native_child_power',fixed)
        if family=='skull_arrow' and 3<=source_row<DONORS[donor][2]:
            fixed=family_contract.get('child_default_power',fixed)
    if donor in family_contract.get('donor_ids',[]) and type(fixed) is int and 0<=fixed<=65535:
        result['power']=fixed
        result['power_input_kind']='native_fixed_source'
    fixed_elements=family_contract.get('fixed_native_elements_by_row',{}).get(str(source_row)) if type(source_row) is int else None
    if donor in family_contract.get('donor_ids',[]) and isinstance(fixed_elements,list) and all(isinstance(name,str) and name in ELEMENT_BITS for name in fixed_elements):
        result['source_elements']=list(dict.fromkeys(fixed_elements))
    snapshot=family_contract.get('native_input_snapshot',{})
    member=family_contract.get('native_input_snapshots_by_donor',{}).get(str(donor))
    if isinstance(member,list):
        # No selected row means no assertion of common input across rows.
        snapshot=member[source_row] if type(source_row) is int and 0<=source_row<len(member) else {}
    if snapshot.get('variant')=='BA' and snapshot.get('before_native_context_filter') is True:
        if _source_visual_matches(visual,snapshot) and effect.hex()==snapshot.get('effect_hex'):
            try:profile=bytes.fromhex(snapshot.get('profile_hex',''))
            except (ValueError,TypeError):profile=b''
            if len(profile)==32:
                source_flags=int.from_bytes(profile[8:12],'little')
                for name,mask in FLAG_FIELDS.items():
                    if name in entry.get('card_attributes',{}):continue
                    active=source_flags&mask
                    result['source_flags'][name]=bool(active) if active in (0,mask) else 'Một phần'
                if 'element' not in entry:result['source_elements']=[name for name,bit in ELEMENT_BITS.items() if profile[2]&bit]
                # This is a reviewed captured source vector, not a generic
                # descriptor. Decode missing requests while preserving known
                # producer values (e.g. Corvus gravity added after setup).
                from native_per_hit import EFFECT_FIELDS,decode_effect_request,effect_value_valid
                for name,(slot,field,limit) in EFFECT_FIELDS.items():
                    value=decode_effect_request(name,int.from_bytes(profile[16+slot*2:18+slot*2],'little'))
                    if name not in result['effects'] and value is not None:
                        result['effects'][name]={field:value}
                defaults=snapshot.get('effect_defaults',family_contract.get('native_source_effect_defaults',{}))
                for name,value in defaults.items():
                    if name not in EFFECT_FIELDS:continue
                    _,field,limit=EFFECT_FIELDS[name]
                    if effect_value_valid(name,value):result['effects'][name]={field:value}
    # Rolling Nuts' native Up child copies its parent's payload before its own
    # overrides. Read explicitly authored upstream fields as inherited inputs;
    # they must not turn the untouched child into a second fixed override.
    advanced=entry.get('advanced') or {}
    if family=='rolling_nuts' and source_row==1 and family_contract.get('child_native_profile_inherits_modified_root') is True and isinstance(advanced,dict) and advanced.get('status')=='EXPERIMENTAL_NATIVE_SOURCE_PROGRAM' and advanced.get('family')==family:
        hits=(advanced.get('multi_hit') or {}).get('hits',[])
        parent=hits[0] if hits and isinstance(hits[0],dict) else {}
        inherited_fields=[]
        if type(parent.get('power')) is int and 0<=parent['power']<=1000:
            result['power']=parent['power'];result['power_input_kind']='parent_source';inherited_fields.append('power')
        for name in FLAG_FIELDS:
            if type(parent.get(name)) is bool:result['source_flags'][name]=parent[name];inherited_fields.append(name)
        from native_per_hit import EFFECT_FIELDS,effect_value_valid
        for name,setting in (parent.get('effects') or {}).items():
            if name not in EFFECT_FIELDS or not isinstance(setting,dict):continue
            field=EFFECT_FIELDS[name][1];value=setting.get(field)
            if effect_value_valid(name,value):result['effects'][name]={field:value};inherited_fields.append('effects.'+name)
        if isinstance(parent.get('elements'),list) and all(name in ELEMENT_BITS for name in parent['elements']):
            result['source_elements']=list(dict.fromkeys(parent['elements']))
            inherited_fields.append('elements')
        if inherited_fields:result['upstream_inheritance']=dict(source_row=0,fields=inherited_fields)
    return result


def describe_card(data, card_id, project, library=None):
    code=verify_rom(data);entry=project.get('cards',{}).get(str(card_id),{})
    donor=entry.get('effect_donor',card_id)
    a,b=offsets(code,card_id);da,db=offsets(code,donor)
    visual,effect,power=effective_metadata(data,card_id,entry)
    original=int.from_bytes(data[a+8:a+10],'little')
    threshold=None
    if code in ('CRBJ','CRRJ') and donor in (114,115,116,197,310) and not entry.get('advanced'):
        from native_card_parameters import threshold_values
        try:threshold=threshold_values(data,card_id,entry)['threshold_hp']
        except ValueError:pass
    lines=[f'Card ID{card_id} · {english_name(card_id)} · mẫu hiệu ứng ID{donor}',
        f'Giá trị dữ liệu gốc: {original} · ngưỡng HP cơ sở: {threshold}' if threshold is not None else f'Damage trong ROM: {original} · damage cơ sở khi xuất: {power}',
        'Đã có chỉnh sửa trong project.' if entry else 'Chưa có chỉnh sửa trong project.',
        'Ngưỡng là đầu vào của hiệu ứng rút HP; các tương tác khi chọn card và bảo vệ mục tiêu vẫn theo game.' if threshold is not None else 'Damage cơ sở là đầu vào của game. Đòn phụ, điều kiện và hệ số riêng có thể đổi damage thực tế.']
    kind=effective_type(data,code,card_id,entry)
    lines.insert(1,f'Loại card: {CLASS_LABELS.get(kind["card_class"],"Chưa nhận diện")} · White Card: {"Bật" if kind["white_card"] else "Tắt"}')
    lines.insert(2,'Hệ card: '+ELEMENT_LABELS.get(kind['element'],f'Chưa nhận diện ({kind["native_element"]})'))
    from hit_elements import ATTRIBUTE_LABELS
    attributes=effective_card_attributes(data,code,card_id,entry)
    lines.insert(3,'Thuộc tính trong dữ liệu card: '+(' + '.join(label for key,label in ATTRIBUTE_LABELS.items() if attributes[key]) or 'Không có Kiếm / Gió / Break'))
    if kind['white_card']:lines.insert(2,'White được chọn tự do khi không bị đè; cơ chế Support Use / Single Use của card bị đè vẫn theo game.')
    inherited=native_hit_values(data,card_id,entry,library)
    if inherited.get('conditional_source_power'):lines.append(inherited['conditional_source_power'])
    if inherited.get('conditional_source_elements'):lines.append(inherited['conditional_source_elements'])
    for name,text in inherited.get('conditional_source_effects',{}).items():lines.append(EFFECT_NAMES[name]+': '+text)
    selection_values=entry.get('selected_modifier')
    if selection_values is None:
        from native_selected_modifier import current_values as stored_selection
        selection_values=stored_selection(data,card_id,entry)
    if selection_values is None and library:
        try:selection_values=library.component('interaction.selection.modifier_element_condition')['contract'].get('native_editor_presets',{}).get(str(donor))
        except (ValueError,KeyError):pass
    if selection_values:
        lines.append('Hiệu ứng khi xác nhận chọn card, áp dụng lên card đã chọn trước:')
        for key,label in [('power_bonus','Cộng damage'),('paralysis_ticks','Gán yêu cầu tê liệt'),('gravity_ticks','Gán yêu cầu gravity')]:
            value=selection_values.get(key)
            if value is not None:lines.append(f'• {label}: {value}'+(' nhịp trạng thái' if key!='power_bonus' else ''))
        if selection_values.get('element_condition'):lines.append('• Chỉ áp dụng khi hệ dữ liệu của card trước là '+ELEMENT_LABELS.get(selection_values['element_condition'],selection_values['element_condition']))
    for name,setting in inherited['effects'].items():
        from native_per_hit import EFFECT_FIELDS
        field=EFFECT_FIELDS[name][1];value=setting[field]
        shown=f'cấp {value}' if field=='level' else f'{value} ô' if field=='distance_cells' else f'{value} nhịp trạng thái'
        lines.append(f'{EFFECT_NAMES[name]} theo mẫu đã phân tích: {shown}.')
    for name in inherited.get('mixed_source_effects',[]):
        lines.append(f'{EFFECT_NAMES[name]}: Khác nhau theo nguồn đòn; chọn hàng tương ứng để xem giá trị.')
    if inherited.get('source_profile_scope'):
        lines.append('Đây là giá trị nguồn đòn đã quan sát, trước phần chỉnh sửa. Số 0 nghĩa là không yêu cầu hiệu ứng trong mẫu này; kết quả còn tùy bối cảnh trận đấu.')
    init_lines=[]
    descriptor_readable=code=='CRBJ'
    if code=='CRRJ':
        from native_rj_module import native_engine_matches
        descriptor_readable=native_engine_matches(data)
    if descriptor_readable:
        desc=ba_descriptor_template(bytes(visual),effect,card_id)
        flags=int.from_bytes(desc[20:24],'little')
        init_lines+=['', 'Cờ ở bước khởi tạo card (đọc từ dữ liệu hiện tại):']
        init_lines.extend(f'• {name}: {"Bật" if flags&bit else "Tắt"}'
            for (key,bit),name in zip(FLAG_FIELDS.items(),FLAG_NAMES) if key not in GUARD_REMOVAL_FIELDS)
        init_lines.append('Nguồn đòn có thể đổi các cờ này sau khởi tạo; chưa coi đây là giá trị cuối của mọi hit.')
        lines+=['','Cờ theo nguồn đòn đã phân tích (trước xử lý điều kiện của game):']
        for key,name in zip(FLAG_FIELDS,FLAG_NAMES):
            value=inherited.get('conditional_source_flags',{}).get(key,inherited['source_flags'].get(key))
            text=('Khác nhau theo nguồn đòn; chọn hàng tương ứng để xem giá trị.' if key in inherited.get('mixed_source_flags',[]) else
                'Bật' if value is True else 'Tắt' if value is False else value or 'Chưa phân loại cho phần đòn này')
            lines.append(f'• {name}: {text}')
        lines.append('Các nhóm mù/lú và hút/đẩy có nhiều bit riêng; “Một phần” không có nghĩa cả nhóm đều bật. Game vẫn xét ngữ cảnh trước va chạm.')
    if library and 1<=donor<=397:
        variant='BA' if code=='CRBJ' else 'RJ'
        native=library.card(donor,variant)
        components=[library.component(k) for k in native['component_ids']]
        bound=[c for c in components if c['id'].startswith('hit.source.')]
        lines+=['', 'Thông tin đã phân tích trong thư viện:']
        if bound:
            from native_source_program import DONORS
            family,_,count=DONORS[donor]
            if family=='bobo_bomb':
                lines.append('Kilo Bomb: cần đòn Hỏa kích hoạt. Chỉnh sửa nguồn đòn chỉ áp dụng cho vụ nổ; bom đang chờ và điều kiện kích nổ vẫn theo game.')
            if family=='leo_kingdom_gx':
                lines.append('Leo Kingdom GX: 12 pha của cùng một nguồn đòn, chọn theo bộ đếm reset va chạm native. Pha bị né vẫn đi qua; không đếm số hit trúng. Để trống giữ giá trị native riêng của pha đó.')
            if family=='panel_storm':
                lines.append('Storm dùng đúng ô nguồn làm căn cứ cho từng hàng hiệu ứng. Ô không phù hợp hoặc đã bị xóa được bỏ qua; đòn trượt không làm dồn hàng.')
                if donor==230:lines.append('Snow Storm còn có phản ứng đóng băng và xóa băng theo ngữ cảnh của game. Chưa coi các phản ứng này là một thời lượng cố định cho mọi hit; ô băng bị xóa có thể làm giảm số lượt phát đòn.')
            if family=='radar_missile':
                lines.append('Radar Missile: tối đa ba hàng theo danh sách mục tiêu game đã chọn và sắp xếp. Chỉ mục tiêu thực sự có trong danh sách mới được bắn; không ép ba lần trúng.')
            if family in ('destroy_missile','extinction_meteor'):
                lines.append('Mỗi hàng theo lượt bắn native; tạo đạn thất bại hoặc bắn trượt không làm dồn hiệu ứng sang hàng kế tiếp. Chọn mục tiêu, đường bay và vị trí rơi vẫn theo game.')
            if family=='thousand_kick':
                lines.append('Thousand Kick: một cú mở đầu và 23 nhịp đá theo pha/đồng hồ native; không chọn hàng theo số hit trúng. Những đòn va chạm cùng nhịp vẫn chịu thứ tự và ưu tiên trạng thái của game.')
            if family=='meteor_of_crimson':
                lines.append('Crimson Dragon phun hai đợt. Mỗi hàng hiệu ứng áp dụng cho các phần đòn thuộc cùng một đợt; đợt bị chặn hoặc đánh trượt không làm dồn hàng. Đường phun và điều kiện ô sân vẫn theo game. Ô lỗ đã được kiểm chứng chặn cột phun; tương tác từng loại vật thể chưa được khái quát.')
            lines.append(f'Mẫu {english_name(donor)}: có thể chỉnh riêng {count} phần nguồn đòn.')
            lines.append('Số phần nguồn đòn không phải số hit chắc chắn trúng mục tiêu.')
            if family=='grave_joker':lines.append('Bốn vai trò: quan tài bay, hai quan tài đứng, và Slash khởi tạo độc lập. HP của quan tài không phải damage đòn đánh.')
            known=set()
            labels={'native_paralysis':'Tê liệt native (nhịp trạng thái)',
                'native_paralysis_ticks':'Tê liệt native (nhịp trạng thái)',
                'native_confuse_ticks':'Lú lẫn native (nhịp trạng thái)',
                'native_black_ink_blind_ticks':'Mù của mực đen (nhịp trạng thái)',
                'native_freeze_ticks':'Đóng băng native (nhịp trạng thái)',
                'native_bubble_ticks':'Bong bóng native (nhịp trạng thái)'}
            def facts(value,admitted=False):
                if not isinstance(value,dict):return
                scope=value.get('scope') or {}
                members=value.get('donor_ids',scope.get('donor_ids') if isinstance(scope,dict) else None)
                if isinstance(members,list):
                    if donor not in members:return
                    admitted=True
                for key,item in value.items():
                    if key in labels:
                        if key=='native_black_ink_blind_ticks' and donor!=28:continue
                        actual=item.get(str(donor)) if isinstance(item,dict) else item if admitted else None
                        if type(actual) is int:known.add(f'{labels[key]}: {actual}')
                    elif key=='variants':facts(item.get(str(donor),{}),True)
                    elif key not in ('cases','custom_cases','cold_case','controls','provenance') and isinstance(item,dict):facts(item,admitted)
            for component in bound:facts(component.get('contract',{}))
            lines.extend('• '+item for item in sorted(known))
            for component in bound:
                obj=component.get('contract',{}).get('native_object',{})
                hp=obj.get('hp',{})
                if type(hp.get('initial')) is int:
                    lines.append(f'HP ban đầu của object: {hp["initial"]} (chưa có backend chỉnh HP object).')
        else:
            if threshold is not None:
                lines.append('Black Hole chế độ gốc: chỉnh ngưỡng HP trong form hiệu ứng. Đây là điều kiện nhận mục tiêu, không phải damage của một hit; giữ handler và hoạt ảnh native.')
                if donor==197:
                    lines.append(f'Darkness Hole dùng nửa ngưỡng (làm tròn xuống) cho loại mục tiêu native <30; ngưỡng hiện tại {threshold} cho mức {threshold//2 if threshold>=0 else "chưa phân loại"}. Các loại khác dùng toàn bộ ngưỡng.')
            elif selection_values:
                lines.append('Có thể chỉnh hiệu ứng chọn card trong form hỗ trợ. Chỉ xem hoặc lưu form chưa đổi sẽ giữ dữ liệu hiện tại.')
            elif donor==120 and any(c['id']=='effect.native.bomblyzer_damage' for c in components):
                from native_bomblyzer import native_values
                try:blast=native_values(data,card_id,entry)
                except ValueError:lines.append('Bomblyzer: chưa xác nhận được damage đầu vào trên ROM này.')
                else:lines.append(f"Bomblyzer hiện tại: damage cơ sở mỗi vụ nổ {blast['base_explosion_damage']}; mỗi vật thể hợp lệ tạo một vụ nổ tác động các ô xung quanh. Chỉnh damage trong form hiệu ứng vẫn giữ handler, hoạt ảnh và ngữ cảnh gốc.")
            elif donor==119 and any(c['id']=='utility.double_stone' for c in components):
                from native_double_stone import current_values
                try:stone=current_values(data,card_id,entry)
                except ValueError:lines.append('Double Stone: chưa xác nhận được HP vật thể trên ROM này.')
                else:lines.append(f"Double Stone hiện tại: HP hai khối đá {stone['hp'][0]} / {stone['hp'][1]}. Chỉnh HP vật thể trong form hiệu ứng; giữ hành động, cách đọc nút bấm và kiểm tra vị trí gốc. HP vật thể tách khỏi damage của card.")
            elif donor==270 and any(c['id']=='interaction.undead_rebirth.native_recall' for c in components):
                from native_undead import native_conditions
                try:native_conditions(data,donor)
                except ValueError:lines.append('Undead Rebirth: chưa xác nhận được điều kiện triệu hồi trên ROM này.')
                else:
                    lines.append('Undead Rebirth gọi lại card triệu hồi hợp lệ được lưu gần nhất. Cần ô lỗ trong vùng game tìm từ hàng hiện tại về phía trước; Holy không thay thế được. Một ô lỗ được khôi phục thành ô thường khi gọi lại thành công.')
                    lines.append('Lần gọi lại dựng thông số từ dữ liệu card hiện tại, không sao chép damage tạm của lần đánh trước. Đã kiểm chứng với Spade Magnes; chưa có backend chỉnh riêng điều kiện, lịch sử hay hiệu ứng gọi lại.')
            elif donor==29 and any(c['id']=='utility.shrink_field' for c in components):
                lines.append('Double Eater thu hẹp hai hàng trên ba cột của sân đối thủ. Game giới hạn số ô theo vị trí nhân vật. Có thể chỉnh phạm vi trong form hỗ trợ; chỉ xem sẽ giữ hiệu ứng gốc.')
            elif donor in range(139,144) and any(c['id']=='utility.trap_panel_placement' for c in components):
                lines.append('Có thể chỉnh loại và vị trí ô bẫy trong form hỗ trợ. Phản đòn, damage và trạng thái bẫy chưa có backend chỉnh riêng; chỉ xem form sẽ giữ toàn bộ card gốc.')
            elif donor==121 and any(c['id']=='utility.divide_line' for c in components):
                from native_divide_line import native_values
                try:line=native_values(data,donor)
                except ValueError:lines.append('Chưa xác định được cấu hình Divide Line của ROM này.')
                else:lines.append('Divide Line hiện tại tạo ô trên cả ba cột của hàng ngay trước mặt nhân vật, theo điều kiện đặt ô gốc. Có thể chọn từng cột trong form hỗ trợ; hàng được tính khi dùng card, không phải một hàng cố định trên sân.')
            elif donor==200 and any(c['id']=='utility.mu_rejection' for c in components):
                from native_mu_rejection import native_values
                try:mu=native_values(data,donor)
                except ValueError:lines.append('Mu Rejection: chưa xác nhận được thông số native hiện tại.')
                else:lines.append(f"Mu Rejection hiện tại: {mu['duration_ticks']} lần cập nhật native; bộ đếm duy trì riêng. Có thể chỉnh thời lượng trong form hỗ trợ; không phải damage hay iframe từng hit.")
            elif donor in (124,205) and any(c['id']=='utility.field_object' for c in components):
                from native_field_objects import current_values as object_values,KINDS
                try:obj=object_values(data,card_id,entry)
                except ValueError:lines.append('Thông số vật thể: chưa xác nhận được ABI hiện tại.')
                else:
                    v=KINDS[obj['kind']]
                    lines.append(f"{english_name(donor)}: HP {obj.get('hp',v['hp'])}; duration {obj.get('duration_ticks',v['duration_ticks'])} native updates; relative column {obj['column_offset']}, forward {obj['forward_tiles']}. Edit these settings in the support form; blank fields inherit native values.")
                    if donor==205 and any(c['id']=='interaction.doppel_mirror.native_dot' for c in components):
                        from native_field_objects import mirror_conditions
                        try:mirror_conditions(data)
                        except ValueError:lines.append('Cơ chế tác động của gương: chưa xác nhận được trên ROM này.')
                        else:lines.append(f"Mirror drains {obj.get('dot_damage',1)} HP per event from opposing targets ahead in the same column, down to a 10 HP floor. Drain damage is editable; the game retains its native cadence and destruction rules.")
            elif donor in (203,250,271) and any(c['id'] in ('utility.buster_max','utility.warrior_blood','utility.warlock_boost') for c in components):
                from native_buff_effects import native_values
                try:buff=native_values(data,donor)
                except ValueError:lines.append('Chưa xác định được giá trị buff trong ROM này; không coi dữ liệu chưa biết là 0.')
                else:
                    if donor==250:lines.append('Warrior Blood hiện tại cấp Super Armor, tăng Buster và HP Bug mức native. Có thể chọn từng thành phần được cấp trong form hỗ trợ; bỏ tick không gỡ khả năng có sẵn từ nguồn khác.')
                    else:lines.append(f'{english_name(donor)} hiện tại: {buff["duration_ticks"]} nhịp cập nhật buff. Nhịp có thể tạm ngừng khi game dừng trận; không quy đổi cố định sang giây. Có thể chỉnh thời lượng trong form hỗ trợ.')
                    if donor==271 and any(c['id']=='interaction.warlock_attack.native_boost' for c in components):
                        lines.append('Với Sword khi lock-on đã kiểm chứng, Warlock Boost cấp bảo vệ riêng cho người dùng và tính xuyên nhấp nháy cho hit. Hiệu chỉnh xuyên theo từng hit có ưu tiên riêng, không tắt bảo vệ người dùng.')
            elif any(c['id'].startswith('utility.') for c in components):
                lines.append('Card có cơ chế hỗ trợ; mở Soạn hiệu ứng card để xem giá trị hiện tại và chỉnh thao tác hỗ trợ.')
            else:lines.append('Chưa có form nguồn đòn được đăng ký cho card này; vẫn sửa được damage cơ sở.')
        lines.append('Phân tích toàn bộ hiệu ứng / chuyển động / mọi tình huống: chưa hoàn tất.')
        if donor==19 and any(c['id']=='interaction.warlock_attack.native_boost' for c in components):
            lines.append('Với Sword lock-on và Warlock Boost đã kiểm chứng: kế thừa giữ phần xuyên nhấp nháy do game cấp; chọn Tắt ở từng hit gỡ riêng phần xuyên. Bảo vệ người dùng card hoạt động độc lập.')
    advanced=entry.get('advanced') or {}
    if descriptor_readable:
        from recovery_templates import RECOVERY_AMOUNTS
        if donor in RECOVERY_AMOUNTS:
            lines+=['',f'Hiệu ứng hồi phục của mẫu: hồi {RECOVERY_AMOUNTS[donor]} HP. Damage cơ sở không phải lượng HP hồi.']
    if advanced.get('operations'):
        lines+=['', 'Các thao tác hỗ trợ đã chỉnh trong project:',json.dumps(advanced['operations'],ensure_ascii=False,indent=2)]
    hits=(advanced.get('multi_hit') or {}).get('hits',[])
    if hits:
        lines+=['', 'Các phần đòn đã chỉnh trong project (ưu tiên sau damage cơ sở):']
        for index,hit in enumerate(hits):
            parts=[f'Damage riêng: {hit["power"]}' if hit.get('power') is not None else f'Damage: đầu vào {power}, giữ phép tính native']
            from hit_elements import ELEMENT_LABELS as HIT_ELEMENT_LABELS,ATTRIBUTE_LABELS
            if hit.get('elements') is not None:parts.append('Hệ damage: '+(' + '.join(HIT_ELEMENT_LABELS[e] for e in hit['elements']) or 'Không hệ'))
            parts.extend(f'{label}: {"Bật" if hit[key] else "Tắt"}' for key,label in ATTRIBUTE_LABELS.items() if hit.get(key) is not None)
            parts.extend(f'{name}: {"Bật" if hit[key] else "Tắt"}' for key,name in zip(FLAG_FIELDS,FLAG_NAMES) if hit.get(key) is not None)
            for key,setting in (hit.get('effects') or {}).items():
                if isinstance(setting,dict):
                    parts.extend(f'{EFFECT_NAMES.get(key,key)}: {v}' for v in setting.values() if v is not None)
            lines.append(f'• Phần {index+1}: '+ '; '.join(parts))
    if advanced.get('steps'):
        lines+=['', 'Chuỗi hành động đang dùng trong project:',json.dumps(advanced['steps'],ensure_ascii=False,indent=2)]
    if entry.get('selected_modifier'):
        lines+=['', 'Sửa card đã chọn trước:',json.dumps(entry['selected_modifier'],ensure_ascii=False,indent=2)]
    return '\n'.join(lines+init_lines)
