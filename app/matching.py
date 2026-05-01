import re
from datetime import datetime, timedelta
from difflib import SequenceMatcher
from app.models import LostItem, FoundItem, Match
from app import db

class ItemMatcher:
    CATEGORY_WEIGHT = 0.3
    TITLE_WEIGHT = 0.25
    DESCRIPTION_WEIGHT = 0.25
    LOCATION_WEIGHT = 0.1
    TIME_WEIGHT = 0.1
    
    CATEGORY_MAP = {
        '电子设备': ['手机', '电脑', '平板', '耳机', '相机', '充电宝', '充电器', 'U盘', '硬盘'],
        '证件卡片': ['身份证', '学生证', '银行卡', '校园卡', '会员卡', '驾驶证', '护照', '社保卡'],
        '钱包手袋': ['钱包', '背包', '书包', '手提包', '挎包', '行李箱', '袋子'],
        '衣物配饰': ['衣服', '裤子', '鞋子', '帽子', '围巾', '手套', '眼镜', '手表', '项链', '戒指'],
        '学习用品': ['书本', '笔记本', '笔', '文具', '计算器', '文件夹'],
        '钥匙': ['钥匙', '钥匙扣'],
        '其他': []
    }
    
    @staticmethod
    def calculate_similarity(str1, str2):
        if not str1 or not str2:
            return 0.0
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    @staticmethod
    def get_category_keywords(category):
        return ItemMatcher.CATEGORY_MAP.get(category, [])
    
    @staticmethod
    def match_category(lost_item, found_item):
        if lost_item.category == found_item.category:
            return 1.0
        
        lost_keywords = ItemMatcher.get_category_keywords(lost_item.category)
        found_keywords = ItemMatcher.get_category_keywords(found_item.category)
        
        for keyword in lost_keywords:
            if keyword.lower() in found_item.title.lower() or keyword.lower() in found_item.description.lower():
                return 0.8
        
        for keyword in found_keywords:
            if keyword.lower() in lost_item.title.lower() or keyword.lower() in lost_item.description.lower():
                return 0.8
        
        return 0.0
    
    @staticmethod
    def match_title(lost_item, found_item):
        return ItemMatcher.calculate_similarity(lost_item.title, found_item.title)
    
    @staticmethod
    def match_description(lost_item, found_item):
        score = ItemMatcher.calculate_similarity(lost_item.description, found_item.description)
        
        lost_keywords = set(re.findall(r'\b\w{3,}\b', lost_item.description.lower()))
        found_keywords = set(re.findall(r'\b\w{3,}\b', found_item.description.lower()))
        
        if lost_keywords and found_keywords:
            common_keywords = lost_keywords.intersection(found_keywords)
            keyword_score = len(common_keywords) / max(len(lost_keywords), len(found_keywords))
            score = (score + keyword_score) / 2
        
        return score
    
    @staticmethod
    def match_location(lost_item, found_item):
        score = ItemMatcher.calculate_similarity(lost_item.lost_location, found_item.found_location)
        
        common_locations = ['图书馆', '教学楼', '食堂', '宿舍', '操场', '体育馆', '行政楼', '校门']
        for location in common_locations:
            if location in lost_item.lost_location and location in found_item.found_location:
                return max(score, 0.9)
        
        return score
    
    @staticmethod
    def match_time(lost_item, found_item):
        time_diff = abs((found_item.found_time - lost_item.lost_time).total_seconds())
        
        if time_diff <= 3600:
            return 1.0
        elif time_diff <= 86400:
            return 0.8
        elif time_diff <= 604800:
            return 0.5
        elif time_diff <= 2592000:
            return 0.3
        else:
            return 0.1
    
    @staticmethod
    def calculate_match_score(lost_item, found_item):
        category_score = ItemMatcher.match_category(lost_item, found_item)
        title_score = ItemMatcher.match_title(lost_item, found_item)
        description_score = ItemMatcher.match_description(lost_item, found_item)
        location_score = ItemMatcher.match_location(lost_item, found_item)
        time_score = ItemMatcher.match_time(lost_item, found_item)
        
        total_score = (
            category_score * ItemMatcher.CATEGORY_WEIGHT +
            title_score * ItemMatcher.TITLE_WEIGHT +
            description_score * ItemMatcher.DESCRIPTION_WEIGHT +
            location_score * ItemMatcher.LOCATION_WEIGHT +
            time_score * ItemMatcher.TIME_WEIGHT
        )
        
        match_reasons = []
        if category_score >= 0.8:
            match_reasons.append(f"物品类别匹配度高 ({int(category_score*100)}%)")
        if title_score >= 0.7:
            match_reasons.append(f"标题描述相似 ({int(title_score*100)}%)")
        if description_score >= 0.6:
            match_reasons.append(f"物品特征描述相似 ({int(description_score*100)}%)")
        if location_score >= 0.7:
            match_reasons.append(f"地点相近 ({int(location_score*100)}%)")
        if time_score >= 0.5:
            match_reasons.append(f"时间吻合 ({int(time_score*100)}%)")
        
        return total_score, "；".join(match_reasons) if match_reasons else "多项特征匹配"
    
    @staticmethod
    def find_matches_for_lost_item(lost_item_id, threshold=0.5):
        lost_item = LostItem.query.get(lost_item_id)
        if not lost_item:
            return []
        
        found_items = FoundItem.query.filter_by(status='pending').all()
        matches = []
        
        for found_item in found_items:
            score, reason = ItemMatcher.calculate_match_score(lost_item, found_item)
            
            if score >= threshold:
                existing_match = Match.query.filter_by(
                    lost_item_id=lost_item.id,
                    found_item_id=found_item.id
                ).first()
                
                if not existing_match:
                    match = Match(
                        lost_item_id=lost_item.id,
                        found_item_id=found_item.id,
                        match_score=score,
                        match_reason=reason
                    )
                    db.session.add(match)
                    matches.append(match)
                else:
                    existing_match.match_score = score
                    existing_match.match_reason = reason
                    matches.append(existing_match)
        
        db.session.commit()
        return matches
    
    @staticmethod
    def find_matches_for_found_item(found_item_id, threshold=0.5):
        found_item = FoundItem.query.get(found_item_id)
        if not found_item:
            return []
        
        lost_items = LostItem.query.filter_by(status='pending').all()
        matches = []
        
        for lost_item in lost_items:
            score, reason = ItemMatcher.calculate_match_score(lost_item, found_item)
            
            if score >= threshold:
                existing_match = Match.query.filter_by(
                    lost_item_id=lost_item.id,
                    found_item_id=found_item.id
                ).first()
                
                if not existing_match:
                    match = Match(
                        lost_item_id=lost_item.id,
                        found_item_id=found_item.id,
                        match_score=score,
                        match_reason=reason
                    )
                    db.session.add(match)
                    matches.append(match)
                else:
                    existing_match.match_score = score
                    existing_match.match_reason = reason
                    matches.append(existing_match)
        
        db.session.commit()
        return matches
    
    @staticmethod
    def run_batch_matching(threshold=0.5):
        lost_items = LostItem.query.filter_by(status='pending').all()
        found_items = FoundItem.query.filter_by(status='pending').all()
        
        matches_created = 0
        
        for lost_item in lost_items:
            for found_item in found_items:
                score, reason = ItemMatcher.calculate_match_score(lost_item, found_item)
                
                if score >= threshold:
                    existing_match = Match.query.filter_by(
                        lost_item_id=lost_item.id,
                        found_item_id=found_item.id
                    ).first()
                    
                    if not existing_match:
                        match = Match(
                            lost_item_id=lost_item.id,
                            found_item_id=found_item.id,
                            match_score=score,
                            match_reason=reason
                        )
                        db.session.add(match)
                        matches_created += 1
                    else:
                        existing_match.match_score = score
                        existing_match.match_reason = reason
        
        db.session.commit()
        return matches_created
